"""
create_admin_user runs in Railway's preDeployCommand. With no ADMIN_MOBILE row
it called create_superuser() without `username` — Django's default manager
requires it — so the TypeError failed preDeploy and held every deploy back.
It also left the new row at role='patient', which IsAdmin refuses.

Run:  python manage.py test users.tests_create_admin_user
"""
import os
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

User = get_user_model()

ENV = {'ADMIN_MOBILE': '9000000201', 'ADMIN_PASSWORD': 'Tw-admin-test-pass-1'}


@mock.patch.dict(os.environ, ENV)
class CreateAdminUserTests(TestCase):
    def test_creates_admin_when_row_missing(self):
        call_command('create_admin_user', stdout=mock.MagicMock())
        user = User.objects.get(mobile=ENV['ADMIN_MOBILE'])
        self.assertEqual(user.role, 'admin')
        self.assertTrue(user.is_staff and user.is_superuser)
        self.assertTrue(user.check_password(ENV['ADMIN_PASSWORD']))

    def test_existing_admin_password_left_alone(self):
        user = User.objects.create(username='a', mobile=ENV['ADMIN_MOBILE'], role='admin')
        user.set_password('changed-in-admin-ui')
        user.save()
        call_command('create_admin_user', stdout=mock.MagicMock())
        user.refresh_from_db()
        self.assertTrue(user.check_password('changed-in-admin-ui'))
