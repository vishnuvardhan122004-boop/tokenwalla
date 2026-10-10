"""
ROADMAP 31 — logout must actually revoke the refresh token.

The app posts /auth/logout/ with no Authorization header, and the view was
IsAuthenticated, so every app logout 401'd and blacklisted nothing: the
refresh token stayed usable for 14 days after "log out". Holding the token is
the credential, so the view now asks for nothing else.

Run:  python manage.py test users.tests_logout
"""
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()

LOGOUT  = '/api/auth/logout/'
REFRESH = '/api/auth/token/refresh/'


class LogoutRevokesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(username='p', mobile='9000000101', role='patient')
        self.refresh = RefreshToken.for_user(self.user)
        self.client = APIClient()

    def assertRevoked(self, token):
        self.assertEqual(self.client.post(REFRESH, {'refresh': token}, format='json')
                         .status_code, 401)

    def test_no_auth_header_still_revokes(self):
        # Exactly what the app sends.
        r = self.client.post(LOGOUT, {'refresh': str(self.refresh)}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertRevoked(str(self.refresh))

    def test_a_stale_access_header_does_not_block_revocation(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer not-a-valid-token')
        r = self.client.post(LOGOUT, {'refresh': str(self.refresh)}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertRevoked(str(self.refresh))

    def test_bad_input_is_400_and_revokes_nothing(self):
        for body in ({}, {'refresh': ''}, {'refresh': 'garbage'}, {'refresh': 12345},
                     {'refresh': str(self.refresh.access_token)}):   # wrong token type
            with self.subTest(body=body):
                self.assertEqual(self.client.post(LOGOUT, body, format='json')
                                 .status_code, 400)
        # The real token is untouched by all of that.
        self.assertEqual(self.client.post(REFRESH, {'refresh': str(self.refresh)},
                                          format='json').status_code, 200)

    def test_twice_is_400_the_second_time(self):
        body = {'refresh': str(self.refresh)}
        self.assertEqual(self.client.post(LOGOUT, body, format='json').status_code, 200)
        self.assertEqual(self.client.post(LOGOUT, body, format='json').status_code, 400)
