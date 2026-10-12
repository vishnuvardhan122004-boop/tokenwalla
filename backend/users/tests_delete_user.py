"""
Admin patient-account deletion (DELETE /api/auth/users/<pk>/).

The thing worth pinning: this is a SCRUB, not a row delete. `Booking.user` and
`Payment.booking` both CASCADE, so a real `user.delete()` would silently take
the captured money, the fee split and the Razorpay ids with it. These tests fail
if someone "simplifies" the view into `user.delete()`.

Run:  python manage.py test users.tests_delete_user
"""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from payments.models import Payment

User = get_user_model()


class DeletePatientTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hindupur', mobile='9000009000', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Rao', specialization='GP',
            mobile='9000009001', fee=200, slots=['09:00 AM'])
        self.patient = User.objects.create(
            username='Ramesh', first_name='Ramesh',
            mobile='9000009002', role='patient')
        self.admin = User.objects.create(
            username='root', mobile='9000009003', role='admin')
        self.client = APIClient()
        self.client.force_authenticate(user=self.admin)

    def url(self, user=None):
        return f'/api/auth/users/{(user or self.patient).id}/'

    def book(self, status):
        """A completed booking carries a Payment — the row that must survive."""
        b = Booking.objects.create(
            user=self.patient, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate(), slot='09:00 AM',
            token=f'TW-{Booking.objects.count()}', status=status,
        )
        Payment.objects.create(
            booking=b, order_id='order_x', payment_id=f'pay_{b.id}', amount=236,
            doctor_fee=Decimal('200.00'), platform_fee=Decimal('5.00'),
            gateway_fee=Decimal('5.00'), gst_amount=Decimal('1.80'),
            final_amount=Decimal('211.80'), status=Payment.PAID,
        )
        return b

    def test_deletes_identity_but_keeps_the_money_trail(self):
        booking = self.book(Booking.COMPLETED)

        res = self.client.delete(self.url())
        self.assertEqual(res.status_code, 200, res.content)

        self.patient.refresh_from_db()
        self.assertEqual(self.patient.status, 'deleted')
        self.assertEqual(self.patient.first_name, '')
        self.assertNotIn('9000009002', self.patient.mobile)
        self.assertFalse(self.patient.has_usable_password())
        self.assertFalse(self.patient.whatsapp_opt_in)

        booking.refresh_from_db()
        self.assertEqual(Payment.objects.filter(booking=booking).count(), 1)
        self.assertEqual(
            Payment.objects.get(booking=booking).final_amount, Decimal('211.80'))

    def test_freed_mobile_can_register_again(self):
        self.client.delete(self.url())
        # unique=True on both fields, so this only works if they were scrubbed
        User.objects.create(username='Ramesh', mobile='9000009002', role='patient')

    def test_open_booking_blocks_deletion(self):
        self.book(Booking.CONFIRMED)
        res = self.client.delete(self.url())
        self.assertEqual(res.status_code, 409, res.content)
        self.patient.refresh_from_db()
        self.assertEqual(self.patient.status, 'active')

    def test_non_patient_is_refused(self):
        staff = User.objects.create(
            username='desk', mobile='9000009004', role='hospital')
        res = self.client.delete(self.url(staff))
        self.assertEqual(res.status_code, 400, res.content)
        staff.refresh_from_db()
        self.assertEqual(staff.status, 'active')

    def test_second_delete_is_refused(self):
        self.assertEqual(self.client.delete(self.url()).status_code, 200)
        self.assertEqual(self.client.delete(self.url()).status_code, 400)

    def test_non_admin_cannot_delete(self):
        self.client.force_authenticate(user=self.patient)
        res = self.client.delete(self.url())
        self.assertEqual(res.status_code, 403, res.content)

    def test_deleted_account_cannot_log_in(self):
        self.patient.set_password('Str0ng!pass1')
        self.patient.save()
        self.client.delete(self.url())
        res = APIClient().post('/api/auth/login/',
                               {'mobile': '9000009002', 'password': 'Str0ng!pass1'})
        self.assertIn(res.status_code, (401, 403), res.content)

    def test_deleted_patients_device_stops_getting_pushes(self):
        from notifications.models import DeviceToken
        DeviceToken.objects.create(user=self.patient, expo_token='ExponentPushToken[p]')
        other = DeviceToken.objects.create(user=self.admin, expo_token='ExponentPushToken[a]')
        self.assertEqual(self.client.delete(self.url()).status_code, 200)
        self.assertFalse(DeviceToken.objects.filter(user=self.patient).exists())
        self.assertTrue(DeviceToken.objects.filter(pk=other.pk).exists())

    def test_deleted_users_token_stops_working(self):
        from rest_framework_simplejwt.tokens import RefreshToken
        access = str(RefreshToken.for_user(self.patient).access_token)
        self.client.delete(self.url())
        anon = APIClient()
        anon.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        self.assertEqual(anon.get('/api/auth/me/').status_code, 401)
