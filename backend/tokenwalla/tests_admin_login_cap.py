"""The Django admin login shares the API login's five-try password cap."""
from django.contrib.auth import get_user_model
from django.test import TestCase

URL = '/secure-admin-tw/login/'
GOOD = 'Corr3ct-Horse-Battery'


class AdminLoginCapTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(
            username='9000000711', mobile='9000000711', password=GOOD, role='admin')

    def post(self, password):
        return self.client.post(URL, {'username': '9000000711', 'password': password,
                                      'next': '/secure-admin-tw/'})

    def test_sixth_try_is_refused_even_with_the_right_password(self):
        for _ in range(5):
            self.assertEqual(self.post('wrong').status_code, 200)   # form re-shown
        r = self.post(GOOD)
        self.assertEqual(r.status_code, 429)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_success_clears_the_count(self):
        for _ in range(4):
            self.post('wrong')
        self.assertEqual(self.post(GOOD).status_code, 302)
        self.client.logout()
        for _ in range(4):
            self.assertEqual(self.post('wrong').status_code, 200)

    def test_page_still_opens(self):
        self.assertEqual(self.client.get(URL).status_code, 200)
