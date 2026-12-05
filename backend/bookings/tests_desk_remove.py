"""Remove a token the desk added by mistake: PATCH /api/bookings/remove/<id>/.

A walk-in or self check-in made in error (wrong doctor, typed twice, the patient
left) had one way out, No-show, which pushes and WhatsApps the patient "no-show"
and records NO_SHOW in the hospital's history. Remove cancels it quietly instead.
What must hold:

- only a ₹0 token made at the desk or by self check-in, still in the queue, with
  no payment, paid reschedule, ₹11 live-queue unlock or Pass on it; anything a
  patient paid for stays No-show or the patient's own cancel;
- nothing is sent to anyone: no push, no WhatsApp, no thread;
- the queue's `can_remove` is the same rule (true exactly when Remove would
  work) and costs no query per row;
- its day number is never handed out again.

Run:  python manage.py test bookings.tests_desk_remove
"""
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from bookings.serializers import BookingSerializer
from bookings.views import WALK_IN_SLOT, _claim_transition
from doctors.models import Doctor
from hospitals.models import Hospital
from payments.fees import compute_live_queue_split
from payments.models import AppointmentPass, LiveQueuePurchase, Payment, ReschedulePayment
from users.auth_views import issue_otp_token

User = get_user_model()
REMOVE = '/api/bookings/remove/{}/'
WALK_IN = '/api/bookings/walk-in/'
QUEUE = '/api/bookings/queue/{}/'
PIN = (13.8283, 77.4930)    # the hospital's map pin; a phone at reception sends this


class _Desk(TestCase):
    """A hospital with a desk, a doctor, a patient, another hospital and an admin.
    Everything that could message anyone is patched, and each test can say so."""

    def setUp(self):
        # The background runner, the Expo push and the Meta call: the three ways
        # No-show reaches a patient (CLAUDE.md trap 1: views fire these on threads).
        for target, name in (('bookings.views._whatsapp_async', 'wa'),
                             ('notifications.push._send', 'push'),
                             ('notifications.whatsapp.send_template', 'template')):
            patcher = mock.patch(target)
            setattr(self, name, patcher.start())
            self.addCleanup(patcher.stop)
        self.today = timezone.localdate()
        self.hospital = Hospital.objects.create(
            name='Sri Sarwodhaya', city='Hindupur', mobile='9000001601', password='x', status='active')
        self.other = Hospital.objects.create(
            name='Other Clinic', city='Hindupur', mobile='9000001602', password='x', status='active')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Anita Rao', specialization='Ortho', mobile='9000001603',
            fee=300, slots=['09:00 AM'], max_per_slot=1, payment_collection_mode='FULL')
        self.patient = User.objects.create(username='pat', mobile='9000001604', role='patient')
        self.desk = self.client_for(User.objects.create(
            username='desk', mobile='9000001605', role='hospital', last_name=str(self.hospital.id)))
        self.n = 0

    def client_for(self, user):
        c = APIClient()
        c.force_authenticate(user)
        return c

    def walk_in(self, **body):
        """A real desk walk-in, made through the endpoint, no WhatsApp asked for."""
        self.n += 1
        data = {'doctor_id': self.doctor.id, 'name': 'Ravi Kumar',
                'mobile': f'98765002{self.n:02d}', **body}
        r = self.desk.post(WALK_IN, data, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        return Booking.objects.get(pk=r.data['id'])

    def token(self, *, status=Booking.CONFIRMED, via='desk', number=None, slot=WALK_IN_SLOT, **kw):
        """A booking written directly, for the many-row tables."""
        self.n += 1
        return Booking.objects.create(
            user=self.patient, doctor=self.doctor, hospital=self.hospital, date=self.today,
            slot=slot, token=f'TW-DR{self.n:03d}-AAAAAA', status=status, booked_via=via,
            day_number=number, reminder_sent=True, **kw)

    def pay(self, kind, b):
        """Put one kind of money on a booking."""
        if kind == 'payment':
            Payment.objects.create(booking=b, order_id=f'order_{b.id}', payment_id=f'pay_{b.id}',
                                   amount=11, status=Payment.PAID)
        elif kind == 'live-queue unlock':
            s = compute_live_queue_split()
            LiveQueuePurchase.objects.create(
                booking=b, order_id=f'order_lq{b.id}', payment_id=f'pay_lq{b.id}',
                amount=s['final_amount'], hospital_share=s['hospital_share'],
                platform_fee=s['platform_fee'], gateway_fee=s['gateway_fee'], gst_amount=s['gst_amount'])
        elif kind == 'paid reschedule':
            ReschedulePayment.objects.create(booking=b, order_id=f'order_rs{b.id}',
                                             payment_id=f'pay_rs{b.id}', signature='', amount=12)
        elif kind == 'pass':
            ap = AppointmentPass.objects.create(
                user=b.user, price=Decimal('40.00'), total_bookings=2, used_bookings=1,
                expires_at=AppointmentPass.default_expiry())
            Booking.objects.filter(pk=b.pk).update(appointment_pass=ap)
        else:
            raise AssertionError(kind)

    MONEY = ('payment', 'live-queue unlock', 'paid reschedule', 'pass')

    def remove(self, booking, client=None):
        return (client or self.desk).patch(REMOVE.format(booking.id))

    def status_of(self, b):
        return Booking.objects.get(pk=b.pk).status

    def quiet(self):
        """Forget everything sent while the fixtures were being made."""
        for m in (self.wa, self.push, self.template):
            m.reset_mock()

    def nothing_was_sent(self):
        self.wa.assert_not_called()
        self.push.assert_not_called()
        self.template.assert_not_called()


class DeskRemoveTests(_Desk):
    def test_a_walk_in_is_removed_and_nobody_is_told(self):
        b = self.walk_in()
        self.quiet()

        r = self.remove(b)

        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual((r.data['id'], r.data['status']), (b.id, 'CANCELLED'))
        self.assertEqual(self.status_of(b), Booking.CANCELLED)
        self.nothing_was_sent()

    def test_no_show_does_message_the_patient_so_the_check_above_means_something(self):
        b = self.walk_in()
        self.quiet()

        self.assertEqual(self.desk.patch(f'/api/bookings/no-show/{b.id}/').status_code, 200)

        self.wa.assert_called_once()
        self.push.assert_called()

    def test_a_removed_token_leaves_the_queue_and_keeps_its_number(self):
        b = self.walk_in()
        self.remove(b)

        q = self.desk.get(QUEUE.format(self.hospital.id)).data
        self.assertEqual([len(q[k]) for k in ('waiting', 'onHold', 'inProgress', 'completed')], [0, 0, 0, 0])
        self.assertEqual(Booking.objects.get(pk=b.pk).day_number, 1)

    def test_a_held_or_called_walk_in_can_be_removed_too(self):
        for status in (Booking.ON_HOLD, Booking.IN_PROGRESS):
            with self.subTest(status):
                b = self.walk_in()
                Booking.objects.filter(pk=b.pk).update(status=status)
                self.assertEqual(self.remove(b).status_code, 200)
                self.assertEqual(self.status_of(b), Booking.CANCELLED)

    def test_a_finished_token_is_refused_and_left_as_it_was(self):
        for status in (Booking.COMPLETED, Booking.CANCELLED, Booking.NO_SHOW):
            with self.subTest(status):
                b = self.walk_in()
                Booking.objects.filter(pk=b.pk).update(status=status)
                r = self.remove(b)
                self.assertEqual(r.status_code, 400, r.content)
                self.assertEqual(r.data['message'],
                                 "This token is already completed, cancelled or marked no-show, "
                                 "so it can't be removed.")
                self.assertEqual(self.status_of(b), status)

    def test_an_online_booking_is_refused_and_left_as_it_was(self):
        for via in ('web', 'app', ''):
            with self.subTest(via):
                b = self.token(via=via, slot='09:00 AM')
                r = self.remove(b)
                self.assertEqual(r.status_code, 400, r.content)
                self.assertEqual(r.data['message'],
                                 'Only a token added at the desk or by self check-in can be removed. '
                                 'Use No-show instead.')
                self.assertEqual(self.status_of(b), Booking.CONFIRMED)

    def test_a_paid_online_booking_is_refused(self):
        b = self.token(via='web', slot='09:00 AM', amount=225)
        self.pay('payment', b)
        r = self.remove(b)
        self.assertEqual(r.status_code, 400, r.content)
        self.assertIn('Only a token added at the desk', r.data['message'])
        self.assertEqual(self.status_of(b), Booking.CONFIRMED)

    def test_a_desk_token_with_any_money_on_it_is_refused(self):
        for kind in self.MONEY:
            with self.subTest(kind):
                b = self.walk_in()
                self.pay(kind, b)
                self.quiet()
                r = self.remove(b)
                self.assertEqual(r.status_code, 400, r.content)
                self.assertEqual(r.data['message'],
                                 "This token has a payment on it, so it can't be removed. "
                                 "Use No-show instead.")
                self.assertEqual(self.status_of(b), Booking.CONFIRMED)
                self.nothing_was_sent()

    def test_a_desk_token_is_known_by_its_number_or_by_how_it_was_made(self):
        # A doctor's 501st token of the day has no number, and other fixtures
        # in this suite make a self check-in with booked_via alone.
        self.assertEqual(self.remove(self.token(via='self', number=None)).status_code, 200)
        self.assertEqual(self.remove(self.token(via='desk', number=None)).status_code, 200)
        self.assertEqual(self.remove(self.token(via='', number=7)).status_code, 200)
        self.assertEqual(self.remove(self.token(via='', number=None)).status_code, 400)

    def test_another_hospitals_desk_is_refused(self):
        b = self.walk_in()
        stranger = self.client_for(User.objects.create(
            username='desk2', mobile='9000001606', role='hospital', last_name=str(self.other.id)))
        r = self.remove(b, stranger)
        self.assertEqual((r.status_code, r.data['message']), (403, 'Access denied.'))
        self.assertEqual(self.status_of(b), Booking.CONFIRMED)

    def test_a_patient_is_refused(self):
        b = self.walk_in()
        r = self.remove(b, self.client_for(self.patient))
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.status_of(b), Booking.CONFIRMED)

    def test_an_admin_may_remove_any_hospitals_token(self):
        b = self.walk_in()
        admin = self.client_for(User.objects.create(
            username='adm', mobile='9000001607', role='admin', is_staff=True))
        self.assertEqual(self.remove(b, admin).status_code, 200)
        self.assertEqual(self.status_of(b), Booking.CANCELLED)

    def test_a_token_that_does_not_exist_is_a_404_in_words(self):
        r = self.desk.patch(REMOVE.format(999999))
        self.assertEqual((r.status_code, r.data['message']), (404, 'Booking not found.'))

    def test_losing_a_race_is_a_409_and_changes_nothing(self):
        b = self.walk_in()

        def another_desk_got_there_first(booking, expected, new_status, **extra):
            Booking.objects.filter(pk=booking.pk).update(status=Booking.NO_SHOW)
            return _claim_transition(booking, expected, new_status, **extra)

        with mock.patch('bookings.views._claim_transition', side_effect=another_desk_got_there_first):
            r = self.remove(b)

        self.assertEqual(r.status_code, 409, r.content)
        self.assertEqual(r.data['message'], 'This booking was updated by someone else. Refresh and try again.')
        self.assertEqual(self.status_of(b), Booking.NO_SHOW)

    def test_a_removed_walk_ins_number_is_never_handed_out_again(self):
        a, b, c = self.walk_in(), self.walk_in(), self.walk_in()
        self.assertEqual([a.day_number, b.day_number, c.day_number], [1, 2, 3])

        self.assertEqual(self.remove(c).status_code, 200)          # the highest number
        self.assertEqual(self.walk_in().day_number, 4)             # not 3 again

        self.assertEqual(self.remove(b).status_code, 200)          # one in the middle
        r = self.desk.post(WALK_IN, {'doctor_id': self.doctor.id, 'name': 'Sita',
                                     'mobile': '9876500299', 'day_number': 2}, format='json')
        self.assertEqual((r.status_code, r.data['code']), (400, 'number_taken'))
        self.assertEqual(self.walk_in().day_number, 5)


@override_settings(SELF_CHECKIN='optional')
class SelfCheckinRemoveTests(_Desk):
    def setUp(self):
        super().setUp()
        cache.clear()
        Hospital.objects.filter(pk=self.hospital.pk).update(
            self_checkin_enabled=True, latitude=PIN[0], longitude=PIN[1])
        # No slots: one walk-in line, so no clock time to depend on.
        Doctor.objects.filter(pk=self.doctor.pk).update(slots=[])

    def test_a_self_check_in_can_be_removed_too(self):
        mobile = '9876500311'
        r = APIClient().post('/api/bookings/self-checkin/', {
            'doctor_id': self.doctor.id, 'mobile': mobile, 'name': 'Ravi Kumar',
            'whatsapp_consent': False, 'lat': PIN[0], 'lng': PIN[1],
            'otp_token': issue_otp_token(mobile)}, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        b = Booking.objects.get(pk=r.data['booking']['id'])
        self.assertEqual(b.booked_via, 'self')
        self.quiet()

        rows = self.desk.get(QUEUE.format(self.hospital.id)).data['waiting']
        self.assertEqual([x['can_remove'] for x in rows], [True])
        r = self.remove(b)

        self.assertEqual((r.status_code, r.data['status']), (200, 'CANCELLED'))
        self.nothing_was_sent()


class CanRemoveTests(_Desk):
    """The queue's `can_remove` is the server's own rule."""

    def rows(self):
        data = self.desk.get(QUEUE.format(self.hospital.id)).data
        return {r['id']: r for k in ('waiting', 'onHold', 'inProgress', 'completed') for r in data[k]}

    def test_it_is_true_exactly_when_remove_would_work(self):
        online = self.token(via='web', slot='09:00 AM')
        paid = self.token(via='web', slot='09:00 AM', amount=225)
        self.pay('payment', paid)
        cases = {
            'a walk-in': (self.walk_in(), True),
            'a self check-in': (self.token(via='self', number=2), True),
            'a held walk-in': (self.token(status=Booking.ON_HOLD, number=3), True),
            'a called walk-in': (self.token(status=Booking.IN_PROGRESS, number=4), True),
            'a finished walk-in': (self.token(status=Booking.COMPLETED, number=5), False),
            'an online booking': (online, False),
            'a paid online booking': (paid, False),
        }
        for kind in self.MONEY:
            b = self.walk_in()
            self.pay(kind, b)
            cases[f'a walk-in with a {kind}'] = (b, False)

        rows = self.rows()
        for name, (b, expected) in cases.items():
            with self.subTest(name):
                self.assertIs(rows[b.id]['can_remove'], expected)

        # And the server agrees with every one of them.
        for name, (b, expected) in cases.items():
            with self.subTest(f'remove: {name}'):
                self.assertEqual(self.remove(b).status_code == 200, expected)

    def test_other_lists_do_not_carry_it(self):
        b = self.token(via='desk', number=1)
        mine = self.client_for(self.patient).get('/api/bookings/my/').data
        rows = mine['results'] if isinstance(mine, dict) else mine
        self.assertEqual([r['id'] for r in rows], [b.id])
        self.assertIsNone(rows[0]['can_remove'])
        self.assertIsNone(BookingSerializer(b).data['can_remove'])

    def test_the_queue_costs_the_same_with_more_rows(self):
        def add_a_set():
            self.walk_in()
            self.token(status=Booking.ON_HOLD, number=100 + self.n)
            self.token(status=Booking.IN_PROGRESS, number=200 + self.n)
            self.token(status=Booking.COMPLETED, number=300 + self.n)
            online = self.token(via='web', slot='09:00 AM', amount=225)
            self.pay('payment', online)
            for kind in ('live-queue unlock', 'paid reschedule'):
                b = self.token(number=400 + self.n)
                self.pay(kind, b)
            ap = self.token(via='web', slot='09:00 AM')
            self.pay('pass', ap)

        def queries():
            with CaptureQueriesContext(connection) as ctx:
                self.assertEqual(self.desk.get(QUEUE.format(self.hospital.id)).status_code, 200)
            return len(ctx)

        add_a_set()
        few = queries()
        for _ in range(4):
            add_a_set()
        self.assertEqual(queries(), few)
