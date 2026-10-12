"""
ROADMAP 29 — a hospital account must not be able to start a booking.

Every app build before 1.5.2 shows a hospital login the patient booking
screens, and the server took the order because create-order and pass/redeem
were plain IsAuthenticated. The UI was the only gate; now the server is.

And the one thing the gate must NOT do: strand money. /verify/ is deliberately
left open, so a hospital order captured before the gate deployed still
reconciles into a booking instead of being refused after capture.

Run:  python manage.py test payments.tests_role_gate
"""
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from bookings.models import Booking
from payments.tests_pass import FUTURE_DATE, PassWorldMixin

User = get_user_model()

ORDER = {'order_id': 'order_x', 'key': 'rzp_test_x'}


@override_settings(PASS_ENABLED=True)
@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
class HospitalCannotBookTests(PassWorldMixin, TestCase):
    def setUp(self):
        self.make_actors()
        self.patient = self.user
        self.hosp_user = User.objects.create(
            username='hosp', mobile='9000000009', role='hospital',
            last_name=str(self.hospital.id))
        self.client.force_authenticate(self.hosp_user)

    def assertRefused(self, r):
        self.assertEqual(r.status_code, 403, r.content)
        self.assertEqual(r.json()['code'], 'role_cannot_book')
        self.assertTrue(r.json()['message'])   # what both clients render

    @mock.patch('payments.views.create_order', return_value=ORDER)
    def test_every_create_order_branch_is_refused_before_the_gateway(self, mock_create):
        bodies = [
            {'doctorId': self.doctor.id},                        # doctor checkout
            {'doctorId': self.doctor.id, 'buyPass': True},       # buying a pass
            {'doctorId': self.doctor.id, 'redeemPass': True},    # spending one (FULL path)
            {'scanId': 999999},                                  # scan: 404 without the gate
            {'amount': 5},                                       # the ₹5 reschedule plan
        ]
        for body in bodies:
            with self.subTest(body=body):
                self.assertRefused(self.client.post(
                    '/api/payment/create-order/', body, format='json'))
        mock_create.assert_not_called()

    def test_free_pass_redemption_is_refused_and_the_credit_is_kept(self):
        ap = self.give_pass(used=1, user=self.hosp_user)
        r = self.client.post('/api/payment/pass/redeem/', {
            'doctorId': self.doctor.id, 'date': FUTURE_DATE, 'slot': '09:00 AM',
        }, format='json')
        self.assertRefused(r)
        ap.refresh_from_db()
        self.assertEqual(ap.used_bookings, 1)
        self.assertFalse(Booking.objects.exists())

    @mock.patch('payments.views.create_order', return_value=ORDER)
    def test_unknown_role_fails_closed(self, mock_create):
        self.hosp_user.role = ''
        self.hosp_user.save(update_fields=['role'])
        self.assertRefused(self.client.post(
            '/api/payment/create-order/', {'doctorId': self.doctor.id}, format='json'))
        mock_create.assert_not_called()

    @mock.patch('payments.views.create_order', return_value=ORDER)
    def test_patient_and_admin_still_book(self, mock_create):
        admin = User.objects.create(username='adm', mobile='9000000008', role='admin')
        for user in (self.patient, admin):
            with self.subTest(role=user.role):
                self.client.force_authenticate(user)
                r = self.client.post('/api/payment/create-order/',
                                     {'doctorId': self.doctor.id}, format='json')
                self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(mock_create.call_count, 2)

    @mock.patch('payments.views.confirm_order_paid')
    def test_a_hospital_order_already_captured_still_reconciles(self, mock_confirm):
        mock_confirm.return_value = (True, 'rzp_pay_legacy', Decimal('25.37'), {
            'plan': 'booking', 'user_id': str(self.hosp_user.id),
            'doctor_id': str(self.doctor.id), 'doctor_fee': '200',
            'collection_mode': 'SERVICE_ONLY', 'pass': '',
        })
        r = self.client.post('/api/payment/verify/', {
            'order_id': 'order_legacy',
            'booking': {'doctorId': self.doctor.id, 'date': FUTURE_DATE, 'slot': '09:00 AM'},
        }, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(Booking.objects.get().payment_id, 'rzp_pay_legacy')
