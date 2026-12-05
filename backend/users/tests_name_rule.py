"""A person's name is letters (any language), not a number: the website's
sign-up rule, now on the server so the app and scripts follow it too."""
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from tokenwalla.utils import NAME_PROBLEM

User = get_user_model()


class RegisterNameTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        cache.clear()

    def register(self, name, mobile):
        cache.set(f'otp_verified:{mobile}', True, timeout=600)
        return self.client.post('/api/auth/register/', {
            'name': name, 'mobile': mobile, 'password': 'pw123456',
        }, format='json')

    def test_a_number_as_the_name_is_refused_in_plain_words(self):
        for i, name in enumerate(['9876543210', '12345', '1Ramesh', 'Ramesh2', '౧౨', 'R', '@@']):
            res = self.register(name, f'91112224{i:02d}')
            self.assertEqual(res.status_code, 400, name)
            self.assertEqual(res.data['name'], [NAME_PROBLEM], name)
        self.assertFalse(User.objects.filter(mobile__startswith='91112224').exists())

    def test_real_names_still_sign_up(self):
        for i, name in enumerate(['Ramesh', 'K. Ramesh', 'B.Sai Kumar', "D'Souza", 'Anne-Marie',
                                  'రమేష్', 'రామ్ కుమార్', 'राम']):
            res = self.register(name, f'91112225{i:02d}')
            self.assertEqual(res.status_code, 201, name)
        self.assertEqual(User.objects.get(mobile='9111222501').first_name, 'K. Ramesh')


class ProfileNameTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(username='9111222600', mobile='9111222600',
                                             password='pw123456', first_name='12345')
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_changing_the_name_to_a_number_is_refused(self):
        self.user.first_name = 'Ramesh'
        self.user.save()
        res = self.client.patch('/api/auth/me/', {'name': '98765'}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.data['message'], NAME_PROBLEM)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Ramesh')

    def test_an_old_number_name_can_be_fixed_and_is_not_blocked_when_resent(self):
        res = self.client.patch('/api/auth/me/', {'name': '12345'}, format='json')
        self.assertEqual(res.status_code, 200)
        res = self.client.patch('/api/auth/me/', {'name': 'K. Ramesh'}, format='json')
        self.assertEqual(res.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'K. Ramesh')
