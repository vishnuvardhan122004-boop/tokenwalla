"""
ROADMAP 65b, fix 3: payout account changes are stamped and shown.

Payouts are wired by hand from the admin Payouts screen. A hospital could
change where a doctor's money goes (UPI, bank, or payout_to_hospital) or its
own account at any time, with nothing to say so — the staff-incentive UPI was
already stamped and flagged, payout accounts were not. A stolen hospital login
turns into money exactly this way. Each change now stamps
`payout_details_changed_at`, and the pending-payouts row carries it so the
screen can flag a recent change before paying.

Run:  python manage.py test payments.tests_payout_change_flag
"""
from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from doctors.models import Doctor
from hospitals.models import Hospital
from payments.models import DoctorLedger
from payments.tests_integration import WorldMixin


class PayoutChangeStampTests(WorldMixin, TestCase):
    def setUp(self):
        self.make_actors(fee=200)
        from django.contrib.auth import get_user_model
        from rest_framework.test import APIClient
        self.staff = get_user_model().objects.create(
            username='9355600001', mobile='9355600001', role='hospital',
            last_name=str(self.hospital.id))
        self.staff_client = APIClient()
        self.staff_client.force_authenticate(self.staff)

    def _doctor_details(self, **data):
        return self.staff_client.put(f'/api/doctors/{self.doctor.id}/payment-details/', data,
                                     format='json')

    def test_changing_a_doctors_upi_stamps_it(self):
        r = self._doctor_details(payment_method='UPI', upi_id='new@okhdfc')
        self.assertEqual(r.status_code, 200, r.content)
        self.doctor.refresh_from_db()
        self.assertIsNotNone(self.doctor.payout_details_changed_at)

    def test_saving_the_same_values_does_not_stamp(self):
        # make_actors gave the doctor a bank account; re-send it unchanged.
        r = self._doctor_details(account_number=self.doctor.bank_account_number,
                                 ifsc_code=self.doctor.ifsc, payout_notes='a note')
        self.assertEqual(r.status_code, 200, r.content)
        self.doctor.refresh_from_db()
        self.assertIsNone(self.doctor.payout_details_changed_at)

    def test_flipping_payout_to_hospital_stamps_it(self):
        Hospital.objects.filter(pk=self.hospital.pk).update(upi_vpa='clinic@okhdfc')
        r = self._doctor_details(payout_to_hospital=True)
        self.assertEqual(r.status_code, 200, r.content)
        self.doctor.refresh_from_db()
        self.assertIsNotNone(self.doctor.payout_details_changed_at)

    def test_a_hospitals_bank_change_stamps_the_hospital(self):
        r = self.staff_client.put(f'/api/hospitals/{self.hospital.id}/payment-details/', {
            'payment_method': 'BANK', 'account_number': '000999888777',
            'ifsc_code': 'HDFC0000999', 'account_holder_name': 'Apollo Clinic',
        }, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.hospital.refresh_from_db()
        self.assertIsNotNone(self.hospital.payout_details_changed_at)

    def test_a_hospital_saving_only_its_incentive_payee_does_not_stamp_the_payout(self):
        r = self.staff_client.put(f'/api/hospitals/{self.hospital.id}/payment-details/',
                                  {'incentive_name': 'Ravi'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.hospital.refresh_from_db()
        self.assertIsNone(self.hospital.payout_details_changed_at)


class PendingPayoutChangedAtTests(WorldMixin, TestCase):
    def setUp(self):
        self.make_actors(fee=200)
        DoctorLedger.objects.create(doctor=self.doctor, amount=Decimal('200.00'),
                                    reason=DoctorLedger.BOOKING_COMPLETED)
        self.admin = self.admin_client()

    def _row(self):
        rows = self.admin.get('/api/payment/payouts/pending/').json()['payouts']
        self.assertEqual(len(rows), 1)
        return rows[0]

    def test_no_stamp_is_null(self):
        self.assertIsNone(self._row()['payout_changed_at'])

    def test_the_doctors_stamp_is_on_the_row(self):
        when = timezone.now() - timedelta(days=2)
        Doctor.objects.filter(pk=self.doctor.pk).update(payout_details_changed_at=when)
        self.assertEqual(self._row()['payout_changed_at'][:19], when.isoformat()[:19])

    def test_a_salaried_doctor_shows_the_hospitals_stamp(self):
        when = timezone.now() - timedelta(days=1)
        Doctor.objects.filter(pk=self.doctor.pk).update(payout_to_hospital=True)
        Hospital.objects.filter(pk=self.hospital.pk).update(
            upi_vpa='clinic@okhdfc', payout_details_changed_at=when)
        self.assertEqual(self._row()['payout_changed_at'][:19], when.isoformat()[:19])

    def test_the_latest_of_the_two_stamps_wins(self):
        older = timezone.now() - timedelta(days=20)
        newer = timezone.now() - timedelta(days=3)
        Doctor.objects.filter(pk=self.doctor.pk).update(
            payout_to_hospital=True, payout_details_changed_at=newer)
        Hospital.objects.filter(pk=self.hospital.pk).update(
            upi_vpa='clinic@okhdfc', payout_details_changed_at=older)
        self.assertEqual(self._row()['payout_changed_at'][:19], newer.isoformat()[:19])
