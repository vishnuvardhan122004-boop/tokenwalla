"""A failed Razorpay call logs its status and x-request-id (Razorpay ticket
#22195552: the SDK keeps only the error text, so support had nothing to look up)."""
import json
from unittest import mock

import requests
from django.test import SimpleTestCase, override_settings

from payments import razorpay_utils


def _reply(status, body, headers=None):
    r = requests.Response()
    r.status_code = status
    r._content = json.dumps(body).encode()
    r.headers.update(headers or {})
    return r


@override_settings(RAZORPAY_KEY_ID='rzp_test_x', RAZORPAY_KEY_SECRET='secret_x')
class FailedCallLoggingTests(SimpleTestCase):

    def setUp(self):
        razorpay_utils._client = None
        self.addCleanup(setattr, razorpay_utils, '_client', None)

    def _call(self, reply):
        def send(adapter, request, **kw):   # what a real adapter does: attach the request
            reply.request = request
            return reply
        with mock.patch('requests.adapters.HTTPAdapter.send', send):
            return razorpay_utils.refund_payment('pay_1', 10, 'rfnd_1')

    def test_403_logs_status_request_id_and_body_never_the_secret(self):
        err = {'error': {'description': 'Access is forbidden', 'code': 'BAD_REQUEST_ERROR'}}
        with self.assertLogs('tokenwalla', 'WARNING') as cm:
            with self.assertRaises(razorpay_utils.razorpay.errors.BadRequestError):
                self._call(_reply(403, err, {'x-request-id': 'req_abc123'}))
        line = '\n'.join(cm.output)
        self.assertIn('razorpay_http_error POST /v1/payments/pay_1/refund -> 403', line)
        self.assertIn('x-request-id=req_abc123', line)
        self.assertIn('Access is forbidden', line)
        self.assertNotIn('secret_x', line)

    def test_a_good_call_logs_nothing(self):
        with self.assertNoLogs('tokenwalla', 'WARNING'):
            self._call(_reply(200, {'id': 'rfnd_9'}))
