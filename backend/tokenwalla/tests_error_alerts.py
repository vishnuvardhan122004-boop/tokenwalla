"""Every 5xx the API answers is logged where Sentry hears it (error_alerts.py)."""
from django.conf import settings
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase

from tokenwalla.error_alerts import AlertOn5xxMiddleware


def run(status, path='/api/bookings/cancel/47/', crash=False):
    request = RequestFactory().patch(path)
    mw = AlertOn5xxMiddleware(lambda r: (mw.process_exception(r, RuntimeError()) if crash else None)
                              or HttpResponse(status=status))
    return mw(request)


class AlertOn5xxTests(SimpleTestCase):
    def test_it_is_switched_on(self):
        self.assertIn('tokenwalla.error_alerts.AlertOn5xxMiddleware', settings.MIDDLEWARE)

    def test_a_handled_502_is_logged_as_an_error(self):
        with self.assertLogs('tokenwalla.errors', 'ERROR') as logs:
            run(502)
        self.assertEqual(logs.output, ['ERROR:tokenwalla.errors:API PATCH /api/bookings/cancel/47/ answered 502'])

    def test_a_4xx_is_the_user_not_a_fault(self):
        with self.assertNoLogs('tokenwalla.errors'):
            run(400)
            run(409)

    def test_a_crash_is_not_sent_twice(self):
        with self.assertNoLogs('tokenwalla.errors'):
            run(500, crash=True)

    def test_the_query_string_never_leaves(self):
        with self.assertLogs('tokenwalla.errors', 'ERROR') as logs:
            run(503, path='/api/shops/bookings/?q=9876543210')
        self.assertNotIn('9876543210', logs.output[0])
