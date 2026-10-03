"""The browse lists must return every row, not the first page of 50.

`REST_FRAMEWORK['PAGE_SIZE']` is 50 and neither client reads `next` — the
website and the app both unwrap `results` and stop. So with the global
paginator in force, doctor 51 did not exist to a patient and nothing errored.
These tests fail if the default paginator is ever restored on either viewset.

Deliberately 51 rows, not 500: 51 is the smallest number that distinguishes
"capped at 50" from "all of them", and the suite pays for every row it creates.
"""
from django.test import TestCase

from doctors.models import Doctor
from hospitals.models import Hospital
from scans.models import Scan


class DoctorListIsNotTruncatedTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9700000001', password='x',
            status='active')
        Doctor.objects.bulk_create([
            Doctor(hospital=cls.hospital, name=f'Dr {i:03d}',
                   specialization='GP', mobile=f'97{i:08d}', fee=200,
                   slots=['09:00 AM'])
            for i in range(51)
        ])

    def test_all_51_doctors_come_back_in_one_response(self):
        r = self.client.get('/api/doctors/')
        self.assertEqual(r.status_code, 200)
        body = r.json()
        # Bare array is the contract both clients already handle (web inline,
        # app via utils/scanCenters.asList).
        self.assertIsInstance(body, list, 'expected a bare array, not a page envelope')
        self.assertEqual(len(body), 51)

    def test_a_caller_can_still_opt_into_paging(self):
        # The ?page= door stays open for whenever a list does get long enough.
        r = self.client.get('/api/doctors/?page=1')
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body['count'], 51)
        self.assertEqual(len(body['results']), 50)
        self.assertIsNotNone(body['next'])


class ScanListIsNotTruncatedTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.centre = Hospital.objects.create(
            name='Vijaya Diagnostics', city='Hyd', mobile='9700001000',
            password='x', kind=Hospital.SCAN_CENTER, status='active',
            svc_scans=Hospital.CAP_ACTIVE)
        Scan.objects.bulk_create([
            Scan(center=cls.centre, name=f'Scan {i:03d}', modality='LAB',
                 price=300, slots=['08:00 AM'])
            for i in range(51)
        ])

    def test_all_51_scans_come_back_in_one_response(self):
        r = self.client.get('/api/scans/')
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertIsInstance(body, list, 'expected a bare array, not a page envelope')
        self.assertEqual(len(body), 51)
