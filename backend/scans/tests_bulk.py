"""
Bulk edit / delete for the dashboard's Select mode — /api/scans/bulk-update/ and
/api/scans/bulk-delete/.

What only these endpoints can break: who may touch which scans, that a bad row
saves nothing, that a bulk edit can never change what a patient is charged
online, and that a test with booking history is hidden rather than deleted (the
database refuses the delete: Booking.scan is PROTECT).

No threads or notifications are involved, so nothing needs patching.
"""
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from scans import importer
from scans.models import Scan
from scans.tests_scan_api import ScanApiMixin

User = get_user_model()
UPDATE = '/api/scans/bulk-update/'
DELETE = '/api/scans/bulk-delete/'


class BulkBase(ScanApiMixin, TestCase):
    def setUp(self):
        cache.clear()   # the user throttle is shared across the whole suite
        self.make_world()
        self.client = self.centre_client(self.centre)

    def update(self, rows, client=None):
        return (client or self.client).post(UPDATE, {'rows': rows}, format='json')

    def delete(self, ids, client=None):
        return (client or self.client).post(DELETE, {'ids': ids}, format='json')

    def book(self, scan):
        patient, _ = User.objects.get_or_create(username='pt', defaults={'mobile': '9000000901'})
        return Booking.objects.create(
            user=patient, scan=scan, hospital=scan.center, date=timezone.localdate(),
            slot='09:00 AM', token='TW-BULK-1')


class BulkUpdateTests(BulkBase):
    def test_each_row_gets_its_own_values(self):
        res = self.update([
            {'id': self.mri.id, 'price': 5000, 'available': False,
             'slots': ['09:00 AM', '09:30 AM'], 'days': ['Mon', 'Tue'], 'prep_instructions': 'No metal'},
            {'id': self.cbc.id, 'price': 330},
        ])
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json(), {'updated': 2})
        self.mri.refresh_from_db()
        self.cbc.refresh_from_db()
        self.assertEqual((self.mri.price, self.mri.available), (5000, False))
        self.assertEqual(self.mri.slots, ['09:00 AM', '09:30 AM'])
        self.assertEqual(self.mri.days, ['Mon', 'Tue'])
        self.assertEqual(self.mri.prep_instructions, 'No metal')
        # A row only changes what it names.
        self.assertEqual(self.cbc.price, 330)
        self.assertEqual(self.cbc.slots, ['09:00 AM'])
        self.assertTrue(self.cbc.available)

    def test_one_bad_row_saves_nothing(self):
        res = self.update([
            {'id': self.mri.id, 'price': 5000},
            {'id': self.cbc.id, 'price': -1},
        ])
        self.assertEqual(res.status_code, 400)
        self.assertEqual([p['name'] for p in res.json()['errors']], ['Complete Blood Count'])
        self.mri.refresh_from_db()
        self.assertEqual(self.mri.price, 4500)

    def test_a_slot_the_booking_code_cannot_read_is_refused(self):
        res = self.update([{'id': self.mri.id, 'slots': ['9 AM']}])
        self.assertEqual(res.status_code, 400)
        self.mri.refresh_from_db()
        self.assertEqual(self.mri.slots, ['09:00 AM', '10:00 AM'])

    def test_the_collection_mode_cannot_be_changed_in_bulk(self):
        res = self.update([{'id': self.mri.id, 'price': 4600,
                            'payment_collection_mode': 'FULL', 'center': self.other_centre.id}])
        self.assertEqual(res.status_code, 200, res.content)
        self.mri.refresh_from_db()
        self.assertEqual(self.mri.price, 4600)
        self.assertEqual(self.mri.payment_collection_mode, Scan.COLLECT_SERVICE_ONLY)
        self.assertEqual(self.mri.center_id, self.centre.id)

    def test_a_row_with_nothing_to_change_is_refused(self):
        self.assertEqual(self.update([{'id': self.mri.id, 'name': 'Renamed'}]).status_code, 400)
        self.mri.refresh_from_db()
        self.assertEqual(self.mri.name, 'MRI Brain')

    def test_another_centres_scan_refuses_the_whole_request(self):
        res = self.update([{'id': self.mri.id, 'price': 1}, {'id': self.other_scan.id, 'price': 1}])
        self.assertEqual(res.status_code, 403)
        self.mri.refresh_from_db()
        self.assertEqual(self.mri.price, 4500)

    def test_a_missing_id_is_a_404_and_saves_nothing(self):
        res = self.update([{'id': self.mri.id, 'price': 1}, {'id': 999999, 'price': 1}])
        self.assertEqual(res.status_code, 404)
        self.mri.refresh_from_db()
        self.assertEqual(self.mri.price, 4500)

    def test_anonymous_and_patients_are_refused(self):
        rows = [{'id': self.mri.id, 'price': 1}]
        self.assertIn(self.update(rows, APIClient()).status_code, (401, 403))
        patient = User.objects.create(username='p2', mobile='9000000902', role='patient')
        c = APIClient()
        c.force_authenticate(patient)
        self.assertEqual(self.update(rows, c).status_code, 403)
        self.mri.refresh_from_db()
        self.assertEqual(self.mri.price, 4500)

    def test_an_admin_may_edit_any_centres_scans(self):
        admin = User.objects.create(username='boss', mobile='9000000903', role='admin')
        c = APIClient()
        c.force_authenticate(admin)
        res = self.update([{'id': self.mri.id, 'price': 1}, {'id': self.other_scan.id, 'price': 2}], c)
        self.assertEqual(res.status_code, 200, res.content)
        self.other_scan.refresh_from_db()
        self.assertEqual(self.other_scan.price, 2)

    def test_more_than_the_cap_is_refused_before_anything_is_looked_up(self):
        rows = [{'id': i, 'price': 1} for i in range(1, importer.MAX_ROWS + 2)]
        self.assertEqual(self.update(rows).status_code, 400)
        self.mri.refresh_from_db()
        self.assertEqual(self.mri.price, 4500)

    def test_malformed_bodies_are_400s(self):
        for body in ({}, {'rows': []}, {'rows': 'x'}, {'rows': [5]}, {'rows': [{'price': 1}]},
                     {'rows': [{'id': '1', 'price': 1}]},
                     {'rows': [{'id': self.mri.id, 'price': 1}, {'id': self.mri.id, 'price': 2}]}):
            res = self.client.post(UPDATE, body, format='json')
            self.assertEqual(res.status_code, 400, body)


class BulkDeleteTests(BulkBase):
    def test_unbooked_tests_are_deleted(self):
        res = self.delete([self.mri.id, self.cbc.id])
        self.assertEqual(res.json(), {'deleted': 2, 'hidden': 0})
        self.assertFalse(Scan.objects.filter(center=self.centre).exists())

    def test_a_test_with_booking_history_is_hidden_not_deleted(self):
        booking = self.book(self.mri)
        res = self.delete([self.mri.id, self.cbc.id])
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json(), {'deleted': 1, 'hidden': 1})
        self.assertFalse(Scan.objects.filter(pk=self.cbc.pk).exists())
        self.mri.refresh_from_db()
        self.assertFalse(self.mri.available)
        booking.refresh_from_db()
        self.assertEqual(booking.scan_id, self.mri.id)

    def test_another_centres_scan_refuses_the_whole_request(self):
        res = self.delete([self.mri.id, self.other_scan.id])
        self.assertEqual(res.status_code, 403)
        self.assertEqual(Scan.objects.filter(pk__in=[self.mri.id, self.other_scan.id]).count(), 2)

    def test_anonymous_is_refused(self):
        self.assertIn(self.delete([self.mri.id], APIClient()).status_code, (401, 403))
        self.assertTrue(Scan.objects.filter(pk=self.mri.pk).exists())

    def test_malformed_bodies_are_400s(self):
        for body in ({}, {'ids': []}, {'ids': 'x'}, {'ids': ['1']}, {'ids': [True]},
                     {'ids': [self.mri.id, self.mri.id]}, [1]):
            res = self.client.post(DELETE, body, format='json')
            self.assertEqual(res.status_code, 400, body)
        self.assertTrue(Scan.objects.filter(pk=self.mri.pk).exists())
