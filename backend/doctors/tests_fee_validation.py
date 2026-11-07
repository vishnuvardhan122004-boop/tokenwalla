"""
ROADMAP 65a.

Fix 1 — a doctor's fee could be saved negative (IntegerField, no minimum), and
checkout then charged less than TokenWalla's own service fee: fee -20 priced a
FULL booking at 5.37, with platform fee and GST recorded that were never
collected and -20 ledgered to the doctor. Scans already refused a negative
price; doctors now refuse a negative fee, slot size or experience, and checkout
refuses a doctor already saved negative.

Fix 2 — FULL online collection (TokenWalla holds the consultation fee until a
manual payout) could be switched on with no payout account on file, which
CLAUDE.md says must never happen. Both doctor paths now refuse it when
switching ON, exactly like the priority-fee check; an already-FULL doctor keeps
saving unrelated edits. (The scan path is scans/tests_full_needs_payout.py.)

Run:  python manage.py test doctors.tests_fee_validation
"""
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from doctors.models import Doctor
from hospitals.models import Hospital

User = get_user_model()

NO_PAYOUT_MSG = 'Add payout details'


@mock.patch('doctors.views._notify_doctor_unavailable', lambda *a, **k: None)
class DoctorFeeTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Fee Clinic', city='Hyd', mobile='9355400001', password='x', status='active')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Fee', specialization='GP',
            mobile='9355400002', fee=200, slots=['09:00 AM'])
        self.staff = User.objects.create(username='9355400001', mobile='9355400001',
                                         role='hospital', last_name=str(self.hospital.id))
        self.client = APIClient()
        self.client.force_authenticate(self.staff)

    def _patch(self, **data):
        return self.client.patch(f'/api/doctors/{self.doctor.id}/', data, format='json')

    # ── Fix 1 ────────────────────────────────────────────────────────────────

    def test_a_negative_fee_is_refused(self):
        r = self._patch(fee=-20)
        self.assertEqual(r.status_code, 400, r.content)
        self.assertIn('fee', r.json()['errors'])
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.fee, 200)

    def test_a_zero_fee_is_allowed(self):
        # Free consultations are legitimate.
        self.assertEqual(self._patch(fee=0).status_code, 200)

    def test_creating_a_doctor_with_a_negative_fee_is_refused(self):
        r = self.client.post('/api/doctors/', {
            'hospital': self.hospital.id, 'name': 'Dr Minus', 'specialization': 'GP',
            'mobile': '9355400003', 'fee': -1, 'slots': ['09:00 AM'],
        }, format='json')
        self.assertEqual(r.status_code, 400, r.content)
        self.assertFalse(Doctor.objects.filter(name='Dr Minus').exists())

    def test_negative_slot_size_and_experience_are_refused(self):
        r = self._patch(max_per_slot=-1)
        self.assertEqual(r.status_code, 400, r.content)
        self.assertIn('max_per_slot', r.json()['errors'])
        r = self._patch(experience=-1)
        self.assertEqual(r.status_code, 400, r.content)
        self.assertIn('experience', r.json()['errors'])

    def test_checkout_refuses_a_doctor_already_saved_negative(self):
        Doctor.objects.filter(pk=self.doctor.pk).update(fee=-20)
        patient = User.objects.create(username='9355400009', mobile='9355400009', role='patient')
        c = APIClient()
        c.force_authenticate(patient)
        with mock.patch('payments.views.create_order',
                        return_value={'order_id': 'o', 'key': 'k'}) as create:
            r = c.post('/api/payment/create-order/', {'doctorId': self.doctor.id}, format='json')
        self.assertEqual(r.status_code, 400, r.content)
        self.assertIn("isn't set up correctly", r.json()['message'])
        create.assert_not_called()

    # ── Fix 2 ────────────────────────────────────────────────────────────────

    def test_switching_to_full_without_payout_details_is_refused(self):
        r = self._patch(payment_collection_mode='FULL')
        self.assertEqual(r.status_code, 400, r.content)
        self.assertIn(NO_PAYOUT_MSG, str(r.json()['errors']))
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.payment_collection_mode, Doctor.COLLECT_SERVICE_ONLY)

    def test_switching_to_full_with_payout_details_is_allowed(self):
        Doctor.objects.filter(pk=self.doctor.pk).update(upi_vpa='rao@okhdfc', payment_method='UPI')
        self.assertEqual(self._patch(payment_collection_mode='FULL').status_code, 200)

    def test_creating_a_doctor_as_full_is_refused(self):
        r = self.client.post('/api/doctors/', {
            'hospital': self.hospital.id, 'name': 'Dr Full', 'specialization': 'GP',
            'mobile': '9355400004', 'fee': 300, 'slots': ['09:00 AM'],
            'payment_collection_mode': 'FULL',
        }, format='json')
        self.assertEqual(r.status_code, 400, r.content)
        self.assertFalse(Doctor.objects.filter(name='Dr Full').exists())

    def test_an_already_full_doctor_without_details_can_still_edit_slots(self):
        Doctor.objects.filter(pk=self.doctor.pk).update(
            payment_collection_mode=Doctor.COLLECT_FULL)
        r = self._patch(slots=['09:00 AM', '10:00 AM'])
        self.assertEqual(r.status_code, 200, r.content)

    def _payment_details(self, **data):
        return self.client.put(f'/api/doctors/{self.doctor.id}/payment-details/', data,
                               format='json')

    def test_payment_details_switch_to_full_without_details_is_refused(self):
        r = self._payment_details(payment_collection_mode='FULL')
        self.assertEqual(r.status_code, 400, r.content)
        self.assertIn(NO_PAYOUT_MSG, str(r.json()['errors']))
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.payment_collection_mode, Doctor.COLLECT_SERVICE_ONLY)

    def test_payment_details_mode_and_upi_in_the_same_save_is_allowed(self):
        # What src/hospital/HPayments.js does: one PUT with both.
        r = self._payment_details(payment_collection_mode='FULL', payment_method='UPI',
                                  upi_id='rao@okhdfc')
        self.assertEqual(r.status_code, 200, r.content)
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.payment_collection_mode, Doctor.COLLECT_FULL)

    def test_payment_details_full_paid_to_a_hospital_with_no_account_is_refused(self):
        r = self._payment_details(payment_collection_mode='FULL', payout_to_hospital=True)
        self.assertEqual(r.status_code, 400, r.content)

    def test_payment_details_full_paid_to_a_hospital_with_an_account_is_allowed(self):
        Hospital.objects.filter(pk=self.hospital.pk).update(upi_vpa='clinic@okhdfc')
        r = self._payment_details(payment_collection_mode='FULL', payout_to_hospital=True)
        self.assertEqual(r.status_code, 200, r.content)

    def test_payment_details_already_full_without_details_can_save_notes(self):
        Doctor.objects.filter(pk=self.doctor.pk).update(
            payment_collection_mode=Doctor.COLLECT_FULL)
        r = self._payment_details(payout_notes='call before paying')
        self.assertEqual(r.status_code, 200, r.content)
