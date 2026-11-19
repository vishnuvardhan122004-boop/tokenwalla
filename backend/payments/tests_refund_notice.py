"""A patient whose payment is refunded by the webhook (or the admin Book button)
is told, because their phone is not the one being answered (ROADMAP 76h)."""
import hashlib
import hmac
import json
from datetime import timedelta
from unittest import mock

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from payments.tests_daily_ops import DailyOpsMixin

HOOK = '/api/payment/razorpay-webhook/'
SECRET = 'whsec_test'


class _Inline:
    """threading.Thread stand-in that runs the target now, in the test."""
    def __init__(self, target=None, **kw):
        self.target = target

    def start(self):
        self.target()


@override_settings(RAZORPAY_WEBHOOK_SECRET=SECRET)
@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
class RefundNoticeTests(DailyOpsMixin, TestCase):

    def setUp(self):
        cache.clear()
        self.make_world()
        self.hospital.status = 'active'
        self.hospital.save(update_fields=['status'])
        self.notes = {'plan': 'booking', 'user_id': str(self.user.id),
                      'doctor_id': str(self.doctor.id), 'pass': '',
                      'doctor_fee': '200', 'collection_mode': 'FULL', 'priority_fee': '0',
                      'date': str(timezone.localdate() - timedelta(days=1)),   # gone
                      'slot': '09:00 AM'}
        self.gw = mock.Mock()
        self.gw.order.fetch.side_effect = lambda oid: {'amount': 22537, 'notes': self.notes}
        self.gw.order.payments.return_value = {'items': [
            {'id': 'pay_lost', 'status': 'captured', 'amount': 22537}]}
        self.gw.payment.refund.return_value = {'id': 'rfnd_1'}
        self.gw.payment.fetch_multiple_refund.return_value = {'items': []}
        patcher = mock.patch('payments.razorpay_utils.get_client', return_value=self.gw)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _hook(self):
        body = json.dumps({'event': 'order.paid', 'payload': {'payment': {'entity': {
            'id': 'pay_lost', 'order_id': 'order_lost', 'status': 'captured'}}}}).encode()
        sig = hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
        return self.client.post(HOOK, data=body, content_type='application/json',
                                HTTP_X_RAZORPAY_SIGNATURE=sig)

    def test_a_refund_made_by_the_webhook_tells_the_patient(self):
        with mock.patch('payments.views._notify_payment_refunded') as tell:
            self._hook()
        self.gw.payment.refund.assert_called_once()
        tell.assert_called_once()
        user_id, text = tell.call_args.args
        self.assertEqual(user_id, self.user.id)
        self.assertIn('refunded in full', text)
        self.assertIn('5–7 working days', text)

    def test_the_webhook_retrying_does_not_tell_them_twice(self):
        with mock.patch('payments.views._notify_payment_refunded') as tell:
            self._hook()
            self._hook()
        tell.assert_called_once()

    def test_a_refund_the_patients_own_phone_asks_for_is_not_pushed_to_them(self):
        phone = APIClient()
        phone.force_authenticate(user=self.user)
        with mock.patch('payments.views._notify_payment_refunded') as tell:
            res = phone.post('/api/payment/verify/', {'order_id': 'order_lost', 'booking': {
                'doctorId': self.doctor.id, 'date': self.notes['date'], 'slot': '09:00 AM'}},
                format='json')
        self.assertTrue(res.data['refunded'])      # they read it on screen
        tell.assert_not_called()

    def test_a_refund_that_could_not_be_sent_still_tells_them_the_team_will(self):
        self.gw.payment.refund.side_effect = Exception('gateway down')
        with mock.patch('payments.views._notify_payment_refunded') as tell:
            self._hook()
        tell.assert_called_once()
        self.assertIn('within 24 hours', tell.call_args.args[1])

    def test_a_failed_refund_retried_by_the_webhook_is_told_once(self):
        self.gw.payment.refund.side_effect = Exception('gateway down')
        with mock.patch('payments.views._notify_payment_refunded') as tell:
            self._hook()
            self._hook()
            self._hook()
        tell.assert_called_once()

    def test_the_notice_pushes_and_whatsapps_in_the_background(self):
        from payments.views import _notify_payment_refunded
        with mock.patch('payments.views.threading.Thread', _Inline), \
                mock.patch('notifications.push.push_to_user') as push, \
                mock.patch('notifications.whatsapp.send_payment_refunded') as wa:
            _notify_payment_refunded(self.user.id, 'Slot full. Refunded.')
        self.assertEqual(push.call_args.kwargs['body'], 'Slot full. Refunded.')
        self.assertEqual(push.call_args.kwargs['data']['screen'], 'my-bookings')
        wa.assert_called_once_with(self.user, 'Slot full. Refunded.')

    def test_a_push_failure_never_stops_the_whatsapp(self):
        from payments.views import _notify_payment_refunded
        with mock.patch('payments.views.threading.Thread', _Inline), \
                mock.patch('notifications.push.push_to_user', side_effect=Exception('x')), \
                mock.patch('notifications.whatsapp.send_payment_refunded') as wa:
            _notify_payment_refunded(self.user.id, 'text')
        wa.assert_called_once()


class RefundWhatsAppTests(DailyOpsMixin, TestCase):

    def setUp(self):
        self.make_world()
        self.user.mobile = '9876543210'

    @override_settings(WHATSAPP_TEMPLATE_PAYMENT_REFUND='')
    def test_nothing_is_sent_until_the_template_is_approved(self):
        from notifications.whatsapp import send_payment_refunded
        with mock.patch('notifications.whatsapp.send_template') as send:
            send_payment_refunded(self.user, 'text')
        send.assert_not_called()

    @override_settings(WHATSAPP_TEMPLATE_PAYMENT_REFUND='payment_refunded')
    def test_it_sends_one_flat_line_and_logs_it(self):
        from notifications.models import WhatsAppLog
        from notifications.whatsapp import send_payment_refunded
        with mock.patch('notifications.whatsapp.send_template',
                        return_value={'success': True, 'message_id': 'wamid.1'}) as send:
            send_payment_refunded(self.user, 'Slot full.\nRefunded\tin full')
        params = send.call_args.kwargs['params']
        self.assertNotIn('\n', params[1])
        self.assertNotIn('\t', params[1])
        self.assertEqual(WhatsAppLog.objects.get().event_type, 'payment_refunded')

    @override_settings(WHATSAPP_TEMPLATE_PAYMENT_REFUND='payment_refunded')
    def test_a_patient_who_opted_out_gets_nothing(self):
        from notifications.whatsapp import send_payment_refunded
        self.user.whatsapp_opt_in = False
        with mock.patch('notifications.whatsapp.send_template') as send:
            send_payment_refunded(self.user, 'text')
        send.assert_not_called()
