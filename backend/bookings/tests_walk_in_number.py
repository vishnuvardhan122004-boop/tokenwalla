"""Walk-ins with no time and an optional token number (ROADMAP 107).

Run:  python manage.py test bookings.tests_walk_in_number
"""
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from bookings.utils import queue_sort_key
from bookings.views import WALK_IN_SLOT
from doctors.models import Doctor
from hospitals.models import Hospital

User = get_user_model()
URL = '/api/bookings/walk-in/'


@mock.patch('bookings.views._whatsapp_async')
class WalkInNumberTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Sri Sarwodhaya', city='Hindupur', mobile='9000000801', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Anita Rao', specialization='Ortho',
            mobile='9000000802', fee=300, slots=['09:00 AM', '10:00 AM'], max_per_slot=1,
            payment_collection_mode='FULL')
        self.staff = User.objects.create(
            username='desk', mobile='9000000803', role='hospital',
            last_name=str(self.hospital.id))
        self.client = APIClient()
        self.client.force_authenticate(self.staff)
        self.n = 0

    def _post(self, **body):
        self.n += 1
        data = {'doctor_id': self.doctor.id, 'name': 'Ravi Kumar',
                'mobile': f'98765001{self.n:02d}', **body}
        return self.client.post(URL, data, format='json')

    def test_no_slot_goes_in_the_walk_in_line_and_is_never_full(self, wa):
        for _ in range(3):    # max_per_slot is 1 and the doctor has slots
            self.assertEqual(self._post().status_code, 201)
        self.assertEqual(set(Booking.objects.values_list('slot', flat=True)), {WALK_IN_SLOT})

    def test_a_blank_slot_is_the_same_as_none(self, wa):
        self.assertEqual(self._post(slot='  ').status_code, 201)
        self.assertEqual(Booking.objects.get().slot, WALK_IN_SLOT)

    def test_a_walk_in_does_not_use_up_an_online_seat(self, wa):
        self._post()
        self.assertEqual(self._post(slot='09:00 AM').status_code, 201)

    def test_an_app_that_sends_a_slot_behaves_as_before(self, wa):
        self.assertEqual(self._post(slot='09:00 AM').status_code, 201)
        r = self._post(slot='09:00 AM')
        self.assertEqual((r.status_code, r.data['code']), (409, 'slot_full'))
        self.assertEqual(self._post(slot='09:00 AM', override_full=True).status_code, 201)
        r = self._post(slot='11:00 AM')
        self.assertEqual((r.status_code, r.data['message']), (400, "Pick one of this doctor's slots."))

    def test_a_typed_number_is_saved(self, wa):
        r = self._post(day_number='15')
        self.assertEqual((r.status_code, r.data['day_number']), (201, 15))

    def test_after_a_typed_15_a_blank_one_gets_16(self, wa):
        self._post(day_number=15)
        self.assertEqual(self._post().data['day_number'], 16)
        self.assertEqual(self._post(day_number='').data['day_number'], 17)

    def test_a_number_already_given_today_is_refused_in_plain_words(self, wa):
        self._post(day_number=15)
        r = self._post(day_number=15)
        self.assertEqual((r.status_code, r.data['code']), (400, 'number_taken'))
        self.assertEqual(r.data['message'],
                         'Token 15 is already given today. Leave it blank for the next number.')
        self.assertEqual(Booking.objects.count(), 1)

    def test_a_cancelled_number_is_still_taken(self, wa):
        self._post(day_number=7)
        Booking.objects.update(status=Booking.CANCELLED)
        self.assertEqual(self._post(day_number=7).data['code'], 'number_taken')

    def test_another_doctor_or_day_may_reuse_a_number(self, wa):
        self._post(day_number=7)
        other = Doctor.objects.create(hospital=self.hospital, name='B', mobile='9000000804', fee=1)
        r = self._post(doctor_id=other.id, day_number=7)
        self.assertEqual(r.status_code, 201)
        Booking.objects.filter(doctor=self.doctor).update(date=timezone.localdate() - timezone.timedelta(days=1))
        self.assertEqual(self._post(day_number=7).status_code, 201)

    def test_a_bad_number_is_refused(self, wa):
        for bad in (0, -3, 501, 'abc', '1.5', True):
            r = self._post(day_number=bad)
            self.assertEqual(r.status_code, 400, bad)
            self.assertIn('between 1 and 500', r.data['message'])
        self.assertEqual(Booking.objects.count(), 0)


class QueueOrderTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='H', city='Hindupur', mobile='9000000811', password='x')
        self.doctor = Doctor.objects.create(hospital=self.hospital, name='D', mobile='9000000812',
                                            fee=1, slots=['09:00 AM'], max_per_slot=9)
        self.user = User.objects.create(username='p', mobile='9876500200', role='patient')
        self.today = timezone.localdate()
        self.i = 0

    def _b(self, slot, day_number=None, at=None, **kw):
        """`at` = (hour, minute) the booking was added, local time; default 08:00,
        so walk-ins in one test share a minute whatever the real clock says."""
        self.i += 1
        b = Booking.objects.create(
            user=self.user, doctor=self.doctor, hospital=self.hospital, date=self.today,
            slot=slot, token=f'TW-{self.i}-AAAAAA', status=Booking.CONFIRMED,
            day_number=day_number, **kw)
        h, m = at or (8, 0)
        added = timezone.localtime().replace(hour=h, minute=m, second=0, microsecond=self.i)
        Booking.objects.filter(pk=b.pk).update(created=added)
        b.refresh_from_db()
        return b

    def _order(self):
        rows = Booking.objects.values('id', 'date', 'slot', 'is_priority', 'day_number', 'created')
        return [r['id'] for r in sorted(rows, key=queue_sort_key)]

    def test_walk_ins_added_in_the_same_minute_go_by_day_number(self):
        a = self._b(WALK_IN_SLOT, 15)
        b = self._b(WALK_IN_SLOT, 3)
        c = self._b(WALK_IN_SLOT, 16)
        self.assertEqual(self._order(), [b.id, a.id, c.id])
        from bookings.serializers import waiting_position
        self.assertEqual([waiting_position(x) for x in (b, a, c)], [1, 2, 3])

    def test_online_order_is_unchanged_slot_then_priority_then_booked_first(self):
        late = self._b('10:00 AM')
        first = self._b('09:00 AM')
        second = self._b('09:00 AM')
        prio = self._b('09:00 AM', is_priority=True)
        self.assertEqual(self._order(), [prio.id, first.id, second.id, late.id])

    def test_a_numbered_walk_in_sorts_before_an_unnumbered_one_in_its_slot(self):
        plain = self._b(WALK_IN_SLOT)
        numbered = self._b(WALK_IN_SLOT, 40)
        self.assertEqual(self._order(), [numbered.id, plain.id])

    # A walk-in waits with whoever's slot it arrived in, not behind the day's
    # last online booking (the doctor sees the patients in the room).
    def test_a_walk_in_sits_between_the_slots_around_when_it_was_added(self):
        self.doctor.slots = ['09:00 AM', '09:30 AM', '10:00 AM', '07:00 PM']
        self.doctor.save()
        nine = self._b('09:00 AM')
        half_nine = self._b('09:30 AM')
        ten = self._b('10:00 AM')
        evening = self._b('07:00 PM')
        walk_in = self._b(WALK_IN_SLOT, 1, at=(9, 40))
        self.assertEqual(self._order(), [nine.id, half_nine.id, walk_in.id, ten.id, evening.id])

    def test_a_walk_in_before_the_first_slot_is_first_in_line(self):
        self.doctor.slots = ['10:00 AM', '07:00 PM']
        self.doctor.save()
        online = [self._b('10:00 AM'), self._b('07:00 PM')]
        walk_in = self._b(WALK_IN_SLOT, 1, at=(9, 30))
        from bookings.serializers import waiting_position
        self.assertEqual(waiting_position(walk_in), 1)
        self.assertEqual([waiting_position(b) for b in online], [2, 3])

    def test_a_walk_in_added_on_a_slot_minute_waits_after_that_slot(self):
        online = self._b('09:00 AM')
        walk_in = self._b(WALK_IN_SLOT, 1, at=(9, 0))
        self.assertEqual(self._order(), [online.id, walk_in.id])
