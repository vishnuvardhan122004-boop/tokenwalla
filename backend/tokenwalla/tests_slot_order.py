"""Slots come back in clock order, whatever order the dashboard saved them in.

Found live 2026-11-14: a doctor page listed 11:00 PM before 09:30 PM, because
the dashboard appends each ticked slot to the list.
"""
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from doctors.models import Doctor
from hospitals.models import Hospital
from scans.models import Scan
from tokenwalla.utils import sort_slots

SAVED = ['05:30 PM', '11:00 PM', '09:30 PM', '09:00 AM', '12:00 AM', '12:30 PM']
CLOCK = ['12:00 AM', '09:00 AM', '12:30 PM', '05:30 PM', '09:30 PM', '11:00 PM']


class SortSlotsTests(SimpleTestCase):
    def test_clock_order_with_noon_and_midnight(self):
        self.assertEqual(sort_slots(SAVED), CLOCK)

    def test_unparseable_slot_keeps_its_place_after_the_rest(self):
        self.assertEqual(sort_slots(['9 AM', '10:00 AM', '08:00 AM', 'later']),
                         ['08:00 AM', '10:00 AM', '9 AM', 'later'])

    def test_empty(self):
        self.assertEqual(sort_slots(None), [])


class ApiSlotOrderTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        hospital = Hospital.objects.create(name='Apollo', city='Hindupur', mobile='9000000611',
                                           status='active', password='x')
        self.doctor = Doctor.objects.create(hospital=hospital, name='Dr Rao', specialization='GP',
                                            mobile='9000000612', fee=200, slots=SAVED)
        centre = Hospital.objects.create(name='Vijaya Diagnostics', city='Hindupur',
                                         mobile='9000000613', status='active', password='x',
                                         kind=Hospital.SCAN_CENTER)
        self.scan = Scan.objects.create(center=centre, name='MRI Brain', modality='MRI',
                                        price=4500, slots=SAVED, days=['Mon'])

    def test_doctor_detail_and_list_are_in_clock_order(self):
        self.assertEqual(self.client.get(f'/api/doctors/{self.doctor.id}/').json()['slots'], CLOCK)
        rows = self.client.get('/api/doctors/').json()
        rows = rows if isinstance(rows, list) else rows['results']
        self.assertEqual(rows[0]['slots'], CLOCK)

    def test_scan_is_in_clock_order(self):
        self.assertEqual(self.client.get(f'/api/scans/{self.scan.id}/').json()['slots'], CLOCK)

    def test_stored_order_is_untouched(self):
        """Only the response is sorted; nothing is rewritten on read."""
        self.client.get(f'/api/doctors/{self.doctor.id}/')
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.slots, SAVED)
