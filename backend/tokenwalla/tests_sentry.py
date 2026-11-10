"""Sentry must never ship patient data. See the SENTRY_OPTIONS block in settings."""
from django.conf import settings
from django.test import SimpleTestCase


class SentryPrivacyTests(SimpleTestCase):
    def test_options_keep_patient_data_out(self):
        self.assertEqual(settings.SENTRY_OPTIONS, {
            'send_default_pii':        False,
            'max_request_body_size':   'never',
            'include_local_variables': False,
            'traces_sample_rate':      0.0,
        })
