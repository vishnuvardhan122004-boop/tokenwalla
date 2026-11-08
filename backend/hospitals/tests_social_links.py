"""
ROADMAP 66d, fix 3: hospital social links must be web links.

HospitalDetailView saved instagram/youtube/facebook as raw strings, and the
public doctor and centre pages render them as <a href>. A `javascript:` value
would be a stored XSS on tokenwalla.com (React 19 blocks it today; the backend
should not rely on that). Blank stays allowed, a bare `instagram.com/x` gets
https:// in front, and any other scheme is refused before anything is saved.

Run:  python manage.py test hospitals.tests_social_links
"""
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from hospitals.models import Hospital

User = get_user_model()


class SocialLinkTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Link Clinic', city='Hyd', mobile='9355900001', password='x', status='active',
            instagram='https://instagram.com/old')
        staff = User.objects.create(username='9355900001', mobile='9355900001',
                                    role='hospital', last_name=str(self.hospital.id))
        self.client = APIClient()
        self.client.force_authenticate(staff)

    def _patch(self, **data):
        return self.client.patch(f'/api/hospitals/{self.hospital.id}/', data, format='json')

    def test_a_javascript_link_is_refused_and_nothing_is_saved(self):
        r = self._patch(instagram='javascript:alert(1)', city='Changed City')
        self.assertEqual(r.status_code, 400, r.content)
        self.hospital.refresh_from_db()
        self.assertEqual(self.hospital.instagram, 'https://instagram.com/old')
        self.assertEqual(self.hospital.city, 'Hyd')

    def test_other_non_web_schemes_are_refused(self):
        for bad in ('data:text/html,<b>x</b>', 'vbscript:msgbox', 'JavaScript:alert(1)'):
            with self.subTest(bad=bad):
                self.assertEqual(self._patch(youtube=bad).status_code, 400)

    def test_a_bare_domain_gets_https(self):
        r = self._patch(instagram='instagram.com/x')
        self.assertEqual(r.status_code, 200, r.content)
        self.hospital.refresh_from_db()
        self.assertEqual(self.hospital.instagram, 'https://instagram.com/x')

    def test_a_full_https_link_is_kept_as_is(self):
        r = self._patch(facebook='https://facebook.com/linkclinic')
        self.assertEqual(r.status_code, 200, r.content)
        self.hospital.refresh_from_db()
        self.assertEqual(self.hospital.facebook, 'https://facebook.com/linkclinic')

    def test_blank_clears_the_link(self):
        r = self._patch(instagram='')
        self.assertEqual(r.status_code, 200, r.content)
        self.hospital.refresh_from_db()
        self.assertEqual(self.hospital.instagram, '')

    def test_a_link_over_300_characters_is_refused(self):
        r = self._patch(youtube='https://youtube.com/' + 'a' * 300)
        self.assertEqual(r.status_code, 400, r.content)
