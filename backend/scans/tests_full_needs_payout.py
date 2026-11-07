"""
ROADMAP 65a, fix 2 for scans: a centre could switch a scan to FULL online
collection (TokenWalla holds the scan price until a manual payout) with no
payout account on file. Refused now when switching ON, as for doctors; a scan
already at FULL keeps saving unrelated edits.

Run:  python manage.py test scans.tests_full_needs_payout
"""
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from hospitals.models import Hospital
from scans.models import Scan

User = get_user_model()


class ScanFullNeedsPayoutTests(TestCase):
    def setUp(self):
        self.centre = Hospital.objects.create(
            name='Payout Diagnostics', city='Hyd', mobile='9355500001',
            status='active', password='x', kind=Hospital.SCAN_CENTER)
        self.scan = Scan.objects.create(
            center=self.centre, name='CT Head', modality='CT', price=2500,
            max_per_slot=1, slots=['09:00 AM'], days=['Mon'],
            payment_collection_mode=Scan.COLLECT_SERVICE_ONLY)
        self.staff = User.objects.create(username='9355500001', mobile='9355500001',
                                         role='hospital', last_name=str(self.centre.id))
        self.client = APIClient()
        self.client.force_authenticate(self.staff)

    def _patch(self, **data):
        return self.client.patch(f'/api/scans/{self.scan.id}/', data, format='json')

    def test_switching_to_full_without_centre_payout_details_is_refused(self):
        r = self._patch(payment_collection_mode='FULL')
        self.assertEqual(r.status_code, 400, r.content)
        self.assertIn('Add payout details', str(r.json()))
        self.scan.refresh_from_db()
        self.assertEqual(self.scan.payment_collection_mode, Scan.COLLECT_SERVICE_ONLY)

    def test_switching_to_full_with_centre_payout_details_is_allowed(self):
        Hospital.objects.filter(pk=self.centre.pk).update(upi_vpa='centre@okhdfc')
        self.assertEqual(self._patch(payment_collection_mode='FULL').status_code, 200)

    def test_creating_a_full_scan_without_details_is_refused(self):
        r = self.client.post('/api/scans/', {
            'center': self.centre.id, 'name': 'MRI Knee', 'modality': 'MRI', 'price': 4000,
            'max_per_slot': 1, 'slots': ['10:00 AM'], 'days': ['Mon'],
            'payment_collection_mode': 'FULL',
        }, format='json')
        self.assertEqual(r.status_code, 400, r.content)
        self.assertFalse(Scan.objects.filter(name='MRI Knee').exists())

    def test_an_already_full_scan_without_details_can_still_edit_its_price(self):
        Scan.objects.filter(pk=self.scan.pk).update(payment_collection_mode=Scan.COLLECT_FULL)
        self.assertEqual(self._patch(price=2600).status_code, 200)
