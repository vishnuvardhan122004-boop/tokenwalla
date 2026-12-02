"""ROADMAP 101 #4: paying twice for one slot is refused before money moves.

UPI looks failed, the patient taps Pay again, and the first payment completes
through the webhook: two tokens, two charges. Create-order now refuses a second
token for the same person, provider, date and slot while the first is active.
Dates from timezone.localdate() (CLAUDE.md trap 2).
"""
from unittest import mock

from django.test import TestCase

from bookings.models import Booking
from payments.tests_integration import FUTURE_DATE, WorldMixin


class AlreadyBookedTests(WorldMixin, TestCase):
    def setUp(self):
        self.make_actors(fee=200)

    def _hold(self, status=Booking.CONFIRMED, for_name=''):
        Booking.objects.create(user=self.user, doctor=self.doctor, hospital=self.hospital,
                               date=FUTURE_DATE, slot='09:00 AM', token=f'TW-AB-{status}-{for_name}',
                               status=status, booked_for_name=for_name)

    def _order(self, **extra):
        with mock.patch('payments.views.create_order',
                        return_value={'order_id': 'o', 'key': 'k'}) as create:
            r = self.client.post('/api/payment/create-order/', {
                'doctorId': self.doctor.id, 'date': FUTURE_DATE, 'slot': '09:00 AM', **extra},
                format='json')
        return r, create

    def test_a_second_token_for_yourself_is_refused_before_any_money(self):
        self._hold()
        r, create = self._order()
        self.assertEqual(r.status_code, 409, r.content)
        self.assertEqual(r.json()['code'], 'already_booked')
        self.assertIn('You already have a token', r.json()['message'])
        create.assert_not_called()

    def test_the_same_family_member_twice_is_refused_another_one_is_not(self):
        self._hold(for_name='Lakshmi')
        r, create = self._order(bookedForName='lakshmi', bookedForMobile='9876543210')
        self.assertEqual(r.status_code, 409, r.content)
        self.assertIn('lakshmi already has a token', r.json()['message'])
        create.assert_not_called()
        r, create = self._order(bookedForName='Ravi', bookedForMobile='9876543211')
        self.assertEqual(r.status_code, 200, r.content)
        r, create = self._order()   # the payer themself
        self.assertEqual(r.status_code, 200, r.content)

    def test_a_cancelled_or_finished_token_does_not_block_booking_again(self):
        self._hold(status=Booking.CANCELLED)
        self._hold(status=Booking.COMPLETED)
        r, create = self._order()
        self.assertEqual(r.status_code, 200, r.content)
        create.assert_called_once()
