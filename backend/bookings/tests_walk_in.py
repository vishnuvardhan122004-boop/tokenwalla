"""POST /api/bookings/walk-in/ — the front desk's token for a patient at the counter.

What must hold:
- the patient's account is reused, or created password-less, so every queue
  message reaches their phone;
- a full slot is a 409 the desk can override, and a slot-less doctor queues
  walk-ins with no cap;
- a walk-in has no Payment, so the payout cron owes nobody anything for it;
- one hospital can't issue tokens for another hospital's doctor.

Run:  python manage.py test bookings.tests_walk_in
"""
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from bookings.views import WALK_IN_SLOT
from doctors.models import Doctor
from hospitals.models import Hospital
from notifications.whatsapp import send_booking_confirmation
from payments.models import DoctorLedger

User = get_user_model()
URL = '/api/bookings/walk-in/'


@mock.patch('bookings.views._whatsapp_async')
class WalkInTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Sri Sarwodhaya', city='Hindupur', mobile='9000000701', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Anita Rao', specialization='Ortho',
            mobile='9000000702', fee=300, slots=['09:00 AM', '10:00 AM'], max_per_slot=1,
            payment_collection_mode='FULL')
        self.staff = User.objects.create(
            username='desk', mobile='9000000703', role='hospital',
            last_name=str(self.hospital.id))
        self.client = APIClient()
        self.client.force_authenticate(self.staff)

    def _post(self, **body):
        data = {'doctor_id': self.doctor.id, 'name': 'Ravi Kumar', 'mobile': '9876500001',
                'slot': '09:00 AM', 'whatsapp_consent': True, **body}
        return self.client.post(URL, data, format='json')

    def test_a_new_patient_gets_a_passwordless_account_and_todays_token(self, wa):
        r = self._post()

        self.assertEqual(r.status_code, 201, r.data)
        user = User.objects.get(mobile='9876500001')
        self.assertEqual((user.role, user.first_name, user.whatsapp_opt_in),
                         ('patient', 'Ravi Kumar', True))
        self.assertFalse(user.has_usable_password())
        b = Booking.objects.get(user=user)
        self.assertEqual((b.date, b.slot, b.status, b.amount), (
            timezone.localdate(), '09:00 AM', Booking.CONFIRMED, 0))
        self.assertTrue(b.queue_access and b.reminder_sent)
        self.assertEqual(r.data['token'], b.token)
        wa.assert_called_once_with(send_booking_confirmation, b, 'walk-in')

    def test_an_existing_patient_is_reused_and_the_walk_in_named(self, wa):
        parent = User.objects.create(username='9876500001', mobile='9876500001',
                                     first_name='Lakshmi', role='patient')
        self._post(name='Sita')

        self.assertEqual(User.objects.filter(mobile='9876500001').count(), 1)
        b = Booking.objects.get(user=parent)
        self.assertEqual(b.booked_for_name, 'Sita')
        parent.refresh_from_db()
        self.assertEqual(parent.first_name, 'Lakshmi')   # their account isn't renamed

    def test_no_consent_sends_nothing_and_stores_the_opt_out(self, wa):
        self._post(whatsapp_consent=False)

        wa.assert_not_called()
        self.assertFalse(User.objects.get(mobile='9876500001').whatsapp_opt_in)

    def test_a_full_slot_is_a_409_the_desk_can_override(self, wa):
        self.assertEqual(self._post(mobile='9876500002').status_code, 201)

        r = self._post()
        self.assertEqual((r.status_code, r.data['code']), (409, 'slot_full'))
        self.assertFalse(User.objects.filter(mobile='9876500001').exists())

        self.assertEqual(self._post(override_full=True).status_code, 201)

    def test_a_slotless_doctor_queues_walk_ins_without_a_cap(self, wa):
        self.doctor.slots = []
        self.doctor.save(update_fields=['slots'])
        for n in range(3):    # max_per_slot is 1
            self.assertEqual(self._post(mobile=f'987650000{n}', slot='').status_code, 201)
        self.assertEqual(set(Booking.objects.values_list('slot', flat=True)), {WALK_IN_SLOT})

    def test_bad_input_is_refused_before_anything_is_written(self, wa):
        for body in ({'slot': '11:00 AM'}, {'mobile': '12345'}, {'name': ' '},
                     {'doctor_id': 'x'}):
            self.assertEqual(self._post(**body).status_code, 400, body)
        self.assertFalse(Booking.objects.exists())
        self.assertFalse(User.objects.filter(role='patient').exists())

    def test_an_unavailable_doctor_is_refused(self, wa):
        self.doctor.available = False
        self.doctor.save(update_fields=['available'])
        self.assertEqual(self._post().status_code, 400)

    def test_another_hospitals_doctor_is_not_found(self, wa):
        other = Hospital.objects.create(name='Other', city='X', mobile='9000000711', password='x')
        theirs = Doctor.objects.create(hospital=other, name='B', specialization='GP',
                                       mobile='9000000712', fee=100, slots=['09:00 AM'])
        self.assertEqual(self._post(doctor_id=theirs.id).status_code, 404)

    def test_a_hospital_or_admin_number_is_refused(self, wa):
        r = self._post(mobile=self.staff.mobile)
        self.assertEqual(r.status_code, 400)
        self.assertFalse(Booking.objects.exists())

    def test_a_patient_cannot_issue_tokens(self, wa):
        patient = User.objects.create(username='p', mobile='9000000799', role='patient')
        self.client.force_authenticate(patient)
        self.assertEqual(self._post().status_code, 403)

    def test_the_payout_cron_owes_nothing_for_a_completed_walk_in(self, wa):
        """FULL doctor, so a paid booking WOULD be ledgered — a walk-in has no
        Payment, and must settle at ₹0 rather than invent a debt."""
        self._post()
        Booking.objects.update(status=Booking.COMPLETED)

        call_command('run_daily_payouts')

        self.assertFalse(DoctorLedger.objects.exists())
        self.assertEqual(Booking.objects.get().doctor_payout_status, Booking.PAYOUT_PAID)


class WalkInFlagTests(TestCase):
    """WALK_IN_ENABLED decides whether the website shows "Add walk-in"; the queue
    tells it. The endpoint itself is untouched (installed apps still post to it)."""

    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Sri Sarwodhaya', city='Hindupur', mobile='9000000711', password='x')
        staff = User.objects.create(
            username='desk2', mobile='9000000713', role='hospital', last_name=str(self.hospital.id))
        self.client = APIClient()
        self.client.force_authenticate(staff)

    def _queue(self):
        return self.client.get(f'/api/bookings/queue/{self.hospital.id}/').json()

    def test_off_by_default(self):
        self.assertIs(self._queue()['walk_in_enabled'], False)

    def test_on_when_the_flag_is_set(self):
        from django.test import override_settings
        with override_settings(WALK_IN_ENABLED=True):
            self.assertIs(self._queue()['walk_in_enabled'], True)
