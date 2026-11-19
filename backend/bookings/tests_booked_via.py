"""Where a token was made — app, website or front desk — for the admin Reports list.

The app's HTTP client sends okhttp (Android) or CFNetwork (iOS) as its
User-Agent; a browser sends its own. The front desk's walk-in is 'desk'.

Run:  python manage.py test bookings.tests_booked_via
"""
from unittest import mock

from django.test import TestCase

from bookings.models import Booking
from payments.fees import compute_fee_breakdown
from payments.tests_integration import FUTURE_DATE, WorldMixin

ANDROID = 'okhttp/4.12.0'
IPHONE = 'TokenWalla/53 CFNetwork/1568.100.1 Darwin/24.0.0'
CHROME = ('Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 '
          '(KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36')


@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
class BookedViaTests(WorldMixin, TestCase):
    def setUp(self):
        self.make_actors(fee=200)
        self.amount = compute_fee_breakdown(200, 'FULL')['final_amount']
        self.tags = {
            'plan': 'booking', 'doctor_fee': '200', 'collection_mode': 'FULL',
            'user_id': str(self.user.id), 'doctor_id': str(self.doctor.id),
        }

    def _book(self, ua=None):
        extra = {'HTTP_USER_AGENT': ua} if ua is not None else {}
        with mock.patch('payments.views.confirm_order_paid',
                        return_value=(True, 'pay_via', self.amount, self.tags)):
            r = self.client.post('/api/payment/verify/', {
                'order_id': 'order_via',
                'booking': {'doctorId': self.doctor.id, 'date': FUTURE_DATE, 'slot': '09:00 AM'},
            }, format='json', **extra)
        self.assertEqual(r.status_code, 200, r.content)
        return Booking.objects.get(payment_id='pay_via')

    def test_android_app(self):
        self.assertEqual(self._book(ANDROID).booked_via, 'app')

    def test_iphone_app(self):
        self.assertEqual(self._book(IPHONE).booked_via, 'app')

    def test_phone_browser_is_website(self):
        self.assertEqual(self._book(CHROME).booked_via, 'web')

    def test_no_user_agent_is_website(self):
        self.assertEqual(self._book('').booked_via, 'web')

    def test_admin_reports_carry_it(self):
        self._book(ANDROID)
        r = self.admin_client().get('/api/payment/reports/')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data['bookings'][0]['booked_via'], 'app')

    @mock.patch('bookings.views._whatsapp_async')
    def test_front_desk_walk_in_is_desk(self, _wa):
        from rest_framework.test import APIClient
        from users.models import User
        staff = User.objects.create(username='desk', mobile='9000000099', role='hospital',
                                    last_name=str(self.hospital.id))
        client = APIClient()
        client.force_authenticate(staff)
        r = client.post('/api/bookings/walk-in/', {
            'doctor_id': self.doctor.id, 'name': 'Ravi', 'mobile': '9876500009',
            'slot': '09:00 AM', 'whatsapp_consent': False,
        }, format='json', HTTP_USER_AGENT=ANDROID)
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(Booking.objects.get(token=r.data['token']).booked_via, 'desk')
