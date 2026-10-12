"""A hospital changing its mobile to one somebody else already holds.

ROADMAP 28, claim 3. `HospitalDetailView.patch` dup-checked the Hospital table
only. Registration checks Hospital AND User, so the two paths disagreed: a
hospital moving to a number a PATIENT already held passed the guard, and then
the view wrote that number onto its own linked User row, where `mobile` and
`username` are both unique. The result was an IntegrityError — a 500 on what
is a plain validation failure.

These tests go red without the User check in `hospitals/views.py`: the first
two raise IntegrityError rather than returning 400.
"""

from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from hospitals.models import Hospital
from users.auth_views import issue_otp_token

User = get_user_model()


class HospitalMobileChangeCollisionTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hindupur', mobile='9000000002', password='x')
        self.staff = User.objects.create(
            username='9000000002', mobile='9000000002', role='hospital',
            last_name=str(self.hospital.id))
        self.client.force_authenticate(self.staff)

    def url(self):
        return f'/api/hospitals/{self.hospital.id}/'

    def patch_mobile(self, new_mobile):
        return self.client.patch(self.url(), {
            'mobile': new_mobile, 'otp_token': issue_otp_token(new_mobile),
        }, format='json')

    def test_mobile_held_by_a_patient_is_refused_not_a_500(self):
        User.objects.create(
            username='9777700001', mobile='9777700001', role='patient')
        res = self.patch_mobile('9777700001')
        self.assertEqual(res.status_code, 400, res.content)
        self.assertIn('already in use', res.json()['message'])
        self.hospital.refresh_from_db()
        self.assertEqual(self.hospital.mobile, '9000000002')

    def test_mobile_held_as_a_username_only_is_refused(self):
        """`username` is unique too, and a row can hold one without the other.

        Checking `mobile` alone leaves the same IntegrityError reachable from
        a legacy row whose username was never kept in step.
        """
        User.objects.create(
            username='9777700002', mobile='9777700003', role='patient')
        res = self.patch_mobile('9777700002')
        self.assertEqual(res.status_code, 400, res.content)
        self.hospital.refresh_from_db()
        self.assertEqual(self.hospital.mobile, '9000000002')

    def test_mobile_held_by_another_hospital_is_still_refused(self):
        """The pre-existing Hospital check must keep working."""
        other = Hospital.objects.create(
            name='Rainbow', city='Hindupur', mobile='9777700004', password='x')
        User.objects.create(
            username='9777700004', mobile='9777700004', role='hospital',
            last_name=str(other.id))
        res = self.patch_mobile('9777700004')
        self.assertEqual(res.status_code, 400, res.content)

    def test_a_free_mobile_still_changes_and_syncs_the_user(self):
        """The guard must not block the thing the endpoint is for."""
        res = self.patch_mobile('9777700009')
        self.assertEqual(res.status_code, 200, res.content)
        self.hospital.refresh_from_db()
        self.staff.refresh_from_db()
        self.assertEqual(self.hospital.mobile, '9777700009')
        self.assertEqual(self.staff.mobile, '9777700009')
        self.assertEqual(self.staff.username, '9777700009')
