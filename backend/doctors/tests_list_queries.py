"""The public doctor list must not query once per doctor (leave_dates was an
N+1: one DoctorLeave SELECT per row). Query count is constant in list size, and
the leave data is still right (future days only, past days dropped)."""
from datetime import timedelta

from django.core.cache import cache
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from doctors.models import Doctor, DoctorLeave
from hospitals.models import Hospital


class DoctorListQueryTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.hospital = Hospital.objects.create(
            name='Query Hospital', city='Hyd', mobile='9000007701', password='x', status='active')

    def _doctor(self, n):
        return Doctor.objects.create(
            hospital=self.hospital, name=f'Dr Q{n}', specialization='GP',
            mobile=f'90000780{n:02d}', fee=200, slots=['09:00 AM'])

    def _queries(self):
        cache.clear()  # the throttle counter is part of the count; start each call fresh
        with CaptureQueriesContext(connection) as q:
            r = APIClient().get('/api/doctors/')
        self.assertEqual(r.status_code, 200)
        return len(q), r

    def test_query_count_does_not_grow_with_doctors(self):
        for n in range(2):
            self._doctor(n)
        small, _ = self._queries()
        for n in range(2, 8):
            self._doctor(n)
        big, _ = self._queries()
        self.assertEqual(small, big)

    def test_leave_dates_future_only(self):
        d = self._doctor(0)
        today = timezone.localdate()
        DoctorLeave.objects.create(doctor=d, date=today - timedelta(days=1), reason='past')
        DoctorLeave.objects.create(doctor=d, date=today + timedelta(days=2), reason='later')
        DoctorLeave.objects.create(doctor=d, date=today + timedelta(days=1), reason='soon')
        _, r = self._queries()
        rows = r.json().get('results', r.json())
        mine = [x for x in rows if x['id'] == d.id][0]
        self.assertEqual([l['reason'] for l in mine['leave_dates']], ['soon', 'later'])
