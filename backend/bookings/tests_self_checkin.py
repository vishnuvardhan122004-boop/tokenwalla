"""Self check-in at reception (ROADMAP 59).

A patient scans the hospital's poster, picks one of today's doctors, proves
their mobile with an OTP and gets the same ₹0 token the desk walk-in makes.

What must hold:
- off until the hospital switches it on (the switch is the pause);
- only today's doctors who are in, only slots with a seat left that started
  less than an hour ago;
- no OTP nonce, no token; a new number needs a name and gets a password-less
  account plus a login; the OTP proof is spent;
- one active token per patient per doctor per day;
- no Payment, so the nightly payout owes nobody anything.

Run:  python manage.py test bookings.tests_self_checkin
"""
from datetime import datetime, time, timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor, DoctorLeave
from hospitals.models import Hospital
from payments.models import DoctorLedger, Payment
from notifications.push import push_new_booking_to_hospital
from notifications.whatsapp import send_booking_confirmation
from users.auth_views import issue_otp_token

User = get_user_model()


def sent(wa):
    """The senders handed to the patched background runner, in order."""
    return [c.args[0] for c in wa.call_args_list]


POST = '/api/bookings/self-checkin/'
TODAY = timezone.localdate()
# 10:00 AM today, in the server's time zone: the clock every test runs at.
TEN_AM = timezone.make_aware(datetime.combine(TODAY, time(10, 0)))
NEW = '9876500011'
PIN = (13.8283, 77.4930)    # the test hospital's map pin; a phone at reception sends this


@override_settings(SELF_CHECKIN='optional')
@mock.patch('django.utils.timezone.now', lambda: TEN_AM)
@mock.patch('bookings.views._whatsapp_async')
class SelfCheckinTests(TestCase):
    def setUp(self):
        cache.clear()
        self.hospital = Hospital.objects.create(
            name='Sri Sarwodhaya', city='Hindupur', mobile='9000000901', password='x',
            status='active', self_checkin_enabled=True,
            latitude=PIN[0], longitude=PIN[1])
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Anita Rao', specialization='Ortho', mobile='9000000902',
            fee=300, max_per_slot=1, slots=['08:00 AM', '09:30 AM', '11:00 AM'])
        self.client = APIClient()

    def info(self):
        return self.client.get(f'{POST}{self.hospital.id}/')

    def post(self, **body):
        if 'otp_token' not in body:
            body['otp_token'] = issue_otp_token(NEW)
        data = {'doctor_id': self.doctor.id, 'slot': '11:00 AM', 'mobile': NEW,
                'name': 'Ravi Kumar', 'whatsapp_consent': True,
                'lat': PIN[0], 'lng': PIN[1], **body}
        return self.client.post(POST, data, format='json')

    # ── the page ────────────────────────────────────────────────────────────
    def test_the_page_lists_todays_open_slots(self, wa):
        r = self.info()
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data['enabled'])
        # 08:00 started two hours ago; 09:30 half an hour ago is still offered.
        self.assertEqual(r.data['doctors'], [{'id': self.doctor.id, 'name': 'Anita Rao', 'fee': 300,
                                              'specialization': 'Ortho',
                                              'slots': ['09:30 AM', '11:00 AM']}])

    def test_off_shows_no_doctors(self, wa):
        self.hospital.self_checkin_enabled = False
        self.hospital.save()
        r = self.info()
        self.assertEqual((r.data['enabled'], r.data['doctors']), (False, []))

    def test_a_full_slot_and_doctors_who_are_not_in_are_left_out(self, wa):
        Booking.objects.create(user=User.objects.create(username='p', mobile='9876500099'),
                               doctor=self.doctor, hospital=self.hospital, date=TODAY,
                               slot='11:00 AM', token='TW-X', status=Booking.CONFIRMED)
        off = Doctor.objects.create(hospital=self.hospital, name='Off', mobile='9000000903',
                                    fee=1, available=False)
        leave = Doctor.objects.create(hospital=self.hospital, name='Leave', mobile='9000000904', fee=1)
        DoctorLeave.objects.create(doctor=leave, date=TODAY)
        not_today = (TODAY + timedelta(days=1)).strftime('%a')
        Doctor.objects.create(hospital=self.hospital, name='Tomorrow', mobile='9000000905',
                              fee=1, days=[not_today])
        r = self.info()
        self.assertEqual([(d['name'], d['slots']) for d in r.data['doctors']],
                         [('Anita Rao', ['09:30 AM'])])
        self.assertNotIn(off.id, [d['id'] for d in r.data['doctors']])

    def test_the_railway_switch_off_closes_it_everywhere(self, wa):
        with override_settings(SELF_CHECKIN='off'):    # the default
            self.assertEqual((self.info().data['enabled'], self.info().data['doctors']), (False, []))
            self.assertEqual(self.post().data['code'], 'paused')

    def test_the_railway_switch_on_opens_it_without_the_hospitals_switch(self, wa):
        self.hospital.self_checkin_enabled = False
        self.hospital.save()
        with override_settings(SELF_CHECKIN='on'):
            self.assertTrue(self.info().data['enabled'])
            self.assertEqual(self.post().status_code, 201)

    def test_an_unknown_value_is_closed(self, wa):
        with override_settings(SELF_CHECKIN='yes please'):
            self.assertFalse(self.info().data['enabled'])

    def test_a_pending_hospital_has_no_page(self, wa):
        self.hospital.status = 'pending'
        self.hospital.save()
        self.assertEqual(self.info().status_code, 404)

    # ── taking a token ──────────────────────────────────────────────────────
    def test_a_new_number_gets_a_passwordless_account_a_login_and_a_free_token(self, wa):
        r = self.post()
        self.assertEqual(r.status_code, 201, r.data)
        user = User.objects.get(mobile=NEW)
        self.assertEqual((user.role, user.first_name), ('patient', 'Ravi Kumar'))
        self.assertFalse(user.has_usable_password())
        b = Booking.objects.get(user=user)
        self.assertEqual((b.date, b.slot, b.status, b.amount, b.booked_via),
                         (TODAY, '11:00 AM', Booking.CONFIRMED, 0, 'self'))
        self.assertFalse(Payment.objects.filter(booking=b).exists())
        self.assertTrue(r.data['access'] and r.data['refresh'])
        self.assertEqual(r.data['booking']['token'], b.token)
        # The patient's WhatsApp (they ticked consent) and the hospital's push.
        self.assertEqual(sent(wa), [send_booking_confirmation, push_new_booking_to_hospital])

    def test_no_otp_no_token(self, wa):
        r = self.post(otp_token='')
        self.assertEqual((r.status_code, r.data['code']), (401, 'otp_required'))
        r = self.post(otp_token='guessed')
        self.assertEqual(r.status_code, 401)
        self.assertFalse(Booking.objects.exists())

    def test_the_otp_proof_is_spent(self, wa):
        token = issue_otp_token(NEW)
        self.assertEqual(self.post(otp_token=token).status_code, 201)
        self.assertEqual(self.post(otp_token=token, slot='09:30 AM').status_code, 401)

    def test_a_new_number_needs_a_name(self, wa):
        r = self.post(name=' ')
        self.assertEqual((r.status_code, r.data['code']), (400, 'name_required'))

    def test_a_signed_in_patient_needs_no_otp(self, wa):
        me = User.objects.create(username='me', mobile='9876500012', role='patient')
        self.client.force_authenticate(me)
        r = self.client.post(POST, {'doctor_id': self.doctor.id, 'slot': '11:00 AM',
                                    'lat': PIN[0], 'lng': PIN[1]}, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertNotIn('access', r.data)
        self.assertEqual(Booking.objects.get().user, me)
        # No consent ticked: no WhatsApp, but reception still gets the push.
        self.assertEqual(sent(wa), [push_new_booking_to_hospital])

    def test_one_token_per_patient_per_doctor_per_day(self, wa):
        first = self.post()
        r = self.post(slot='09:30 AM')
        self.assertEqual((r.status_code, r.data['code']), (409, 'already'))
        self.assertEqual(r.data['booking']['token'], first.data['booking']['token'])
        self.assertEqual(Booking.objects.count(), 1)

    def test_paused_refuses(self, wa):
        self.hospital.self_checkin_enabled = False
        self.hospital.save()
        r = self.post()
        self.assertEqual((r.status_code, r.data['code']), (409, 'paused'))
        wa.assert_not_called()          # a refused check-in pushes nobody

    def test_a_full_or_finished_slot_refuses(self, wa):
        for slot in ('08:00 AM', '04:00 PM'):   # over; not one of the doctor's
            self.assertEqual(self.post(slot=slot).data.get('code'), 'slot_full')

    def test_a_doctor_not_in_today_refuses(self, wa):
        self.doctor.available = False
        self.doctor.save()
        self.assertEqual(self.post().status_code, 409)

    def test_a_hospital_or_admin_number_is_refused(self, wa):
        User.objects.create(username='h', mobile=NEW, role='hospital')
        self.assertEqual(self.post().status_code, 400)
        self.assertFalse(Booking.objects.exists())

    def test_the_nightly_payout_owes_nothing(self, wa):
        self.post()
        Booking.objects.update(status=Booking.COMPLETED)
        call_command('run_daily_payouts')
        self.assertFalse(DoctorLedger.objects.filter(amount__gt=0).exists())


    def test_the_hospital_push_says_self_check_in(self, wa):
        self.assertEqual(self.post().status_code, 201)
        b = Booking.objects.get()
        with mock.patch('notifications.push.push_to_hospital') as push:
            push_new_booking_to_hospital(b)
        hospital_id, = push.call_args.args
        self.assertEqual(hospital_id, self.hospital.id)
        self.assertEqual(push.call_args.kwargs['title'], '🔔 Self check-in')
        self.assertIn('took a token at reception', push.call_args.kwargs['body'])
        self.assertIn(b.token, push.call_args.kwargs['body'])


class SelfCheckinSwitchTests(TestCase):
    """The hospital turns it on and off in Profile (PATCH /hospitals/<pk>/)."""

    def setUp(self):
        self.hospital = Hospital.objects.create(name='H', city='Hindupur', mobile='9000000911',
                                                password='x', status='active',
                                                latitude=PIN[0], longitude=PIN[1])
        self.staff = User.objects.create(username='desk', mobile='9000000912', role='hospital',
                                         last_name=str(self.hospital.id))
        self.client = APIClient()
        self.client.force_authenticate(self.staff)

    def test_the_hospital_object_says_the_railway_switch(self):
        url = f'/api/hospitals/{self.hospital.id}/'
        self.assertEqual(self.client.get(url).data['self_checkin_mode'], 'off')   # the default
        with override_settings(SELF_CHECKIN='on'):
            d = self.client.get(url).data
            self.assertEqual((d['self_checkin_mode'], d['self_checkin_open']), ('on', True))

    @override_settings(SELF_CHECKIN='optional')
    def test_off_by_default_then_on_then_off(self):
        url = f'/api/hospitals/{self.hospital.id}/'
        self.assertFalse(self.client.get(url).data['self_checkin_enabled'])
        for value, expect in ((True, True), ('false', False), ('yes', False)):
            self.client.patch(url, {'self_checkin_enabled': value}, format='json')
            self.hospital.refresh_from_db()
            self.assertEqual(self.hospital.self_checkin_enabled, expect, value)
