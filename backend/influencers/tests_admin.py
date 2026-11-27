"""
Admin side of influencer promo codes (ROADMAP 81, slice 3): approve, see the
numbers, and record a manual payout.

Run:  python manage.py test influencers.tests_admin
"""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from influencers.models import Influencer, InfluencerCommission

User = get_user_model()


class AdminWorld:
    def setUp(self):
        cache.clear()
        self.admin = User.objects.create(username='9000000001', mobile='9000000001',
                                         first_name='Admin', role='admin')
        self.client = APIClient()
        self.client.force_authenticate(self.admin)
        self.hospital = Hospital.objects.create(name='A', city='H', mobile='9000000002',
                                                password='x')
        self.doctor = Doctor.objects.create(hospital=self.hospital, name='Dr',
                                            specialization='GP', mobile='9000000003',
                                            fee=200, slots=['09:00 AM'])
        self.inf_user = User.objects.create(username='9333300001', mobile='9333300001',
                                            first_name='Insta', role='patient')
        self.inf = Influencer.objects.create(user=self.inf_user, instagram_id='insta_star',
                                             code='STAR5', upi_id='star@okaxis',
                                             status=Influencer.ACTIVE)
        # Mark paid WhatsApps the influencer: never let a test reach Meta.
        p = mock.patch('notifications.whatsapp.send_template',
                       return_value={'success': True, 'message_id': 'wamid.1', 'error': None})
        self.send = p.start()
        self.addCleanup(p.stop)

    def pay(self, **over):
        body = {'influencer_id': self.inf.id, 'amount': '100.00', 'utr': 'UTR123', **over}
        return self.client.post('/api/influencers/payouts/mark-paid/', body, format='json')

    def earn(self, n, paid=False):
        """n completed bookings, each ₹5 owed (or already paid)."""
        for _ in range(n):
            patient = User.objects.create(username=f'96{User.objects.count():08d}',
                                          mobile=f'96{User.objects.count():08d}', role='patient')
            b = Booking.objects.create(user=patient, doctor=self.doctor, hospital=self.hospital,
                                       date=timezone.localdate(), slot='09:00 AM',
                                       status=Booking.COMPLETED,
                                       token=f't{Booking.objects.count() + 1}')
            InfluencerCommission.objects.create(
                influencer=self.inf, booking=b, amount=Decimal('5.00'),
                paid_at=timezone.now() if paid else None, utr='OLD' if paid else '')


class AdminListAndReviewTests(AdminWorld, TestCase):
    def test_list_shows_instagram_payout_details_stats_and_counts(self):
        self.earn(2)
        r = self.client.get('/api/influencers/list/?status=active').json()
        self.assertEqual(r['counts'], {'pending': 0, 'active': 1, 'rejected': 0})
        row = r['results'][0]
        self.assertEqual((row['instagram_id'], row['instagram_url'], row['upi_id'], row['code']),
                         ('insta_star', 'https://www.instagram.com/insta_star/',
                          'star@okaxis', 'STAR5'))
        self.assertEqual(row['stats']['earned'], '10.00')
        self.assertEqual(self.client.get('/api/influencers/list/?status=pending')
                         .json()['results'], [])

    def test_approve_and_reject(self):
        Influencer.objects.filter(pk=self.inf.pk).update(status=Influencer.PENDING)
        r = self.client.post(f'/api/influencers/{self.inf.id}/review/', {'action': 'approve'},
                             format='json')
        self.assertEqual((r.status_code, r.json()['status']), (200, 'active'))
        self.inf.refresh_from_db()
        self.assertIsNotNone(self.inf.reviewed_at)
        r = self.client.post(f'/api/influencers/{self.inf.id}/review/', {'action': 'reject'},
                             format='json')
        self.assertEqual(r.json()['status'], 'rejected')
        self.assertEqual(self.client.post(f'/api/influencers/{self.inf.id}/review/',
                                          {'action': 'x'}, format='json').status_code, 400)
        self.assertEqual(self.client.post('/api/influencers/9999/review/',
                                          {'action': 'approve'}, format='json').status_code, 404)

    def test_a_rejected_influencers_code_stops_working_at_checkout(self):
        from influencers.utils import find_active
        self.assertIsNotNone(find_active('STAR5'))
        self.client.post(f'/api/influencers/{self.inf.id}/review/', {'action': 'reject'},
                         format='json')
        self.assertIsNone(find_active('STAR5'))

    def test_admin_only(self):
        for who in (None, self.inf_user):
            self.client.force_authenticate(who)
            for method, url in (('get', '/api/influencers/list/'),
                                ('post', f'/api/influencers/{self.inf.id}/review/'),
                                ('get', '/api/influencers/payouts/'),
                                ('post', '/api/influencers/payouts/mark-paid/')):
                r = getattr(self.client, method)(url, {}, format='json') if method == 'post' \
                    else self.client.get(url)
                self.assertIn(r.status_code, (401, 403), (who, url))


class PayoutTests(AdminWorld, TestCase):

    def test_payouts_list_who_is_owed_and_who_can_be_paid(self):
        self.earn(20)                       # ₹100: payable
        other_user = User.objects.create(username='9333300002', mobile='9333300002',
                                         first_name='Two', role='patient')
        two = Influencer.objects.create(user=other_user, instagram_id='two', code='TWO',
                                        status=Influencer.ACTIVE)
        b = Booking.objects.create(user=self.inf_user, doctor=self.doctor, hospital=self.hospital,
                                   date=timezone.localdate(), slot='09:00 AM',
                                   status=Booking.COMPLETED, token='tx')
        InfluencerCommission.objects.create(influencer=two, booking=b, amount=Decimal('5.00'))
        r = self.client.get('/api/influencers/payouts/').json()
        self.assertEqual(r['min_payout'], '100.00')
        got = {x['code']: (x['owed'], x['payable']) for x in r['results']}
        self.assertEqual(got, {'STAR5': ('100.00', True), 'TWO': ('5.00', False)})

    def test_mark_paid_settles_every_unpaid_row_once_with_the_utr(self):
        self.earn(20)
        self.earn(3, paid=True)             # already paid: untouched
        r = self.pay()
        self.assertEqual((r.status_code, r.json()['paid'], r.json()['visits']), (200, '100.00', 20))
        unpaid = InfluencerCommission.objects.filter(paid_at__isnull=True)
        self.assertFalse(unpaid.exists())
        self.assertEqual(InfluencerCommission.objects.filter(utr='UTR123').count(), 20)
        self.assertEqual(InfluencerCommission.objects.filter(utr='OLD').count(), 3)
        again = self.pay()                  # a second tap pays nothing
        self.assertEqual(again.status_code, 400)

    def test_below_the_minimum_is_refused(self):
        self.earn(19)                       # ₹95
        r = self.pay(amount='95.00')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(InfluencerCommission.objects.filter(paid_at__isnull=False).count(), 0)

    def test_a_changed_amount_is_refused_not_paid_short(self):
        self.earn(21)                       # ₹105 now, the page said ₹100
        r = self.pay(amount='100.00')
        self.assertEqual(r.status_code, 409)
        self.assertEqual(InfluencerCommission.objects.filter(paid_at__isnull=False).count(), 0)

    def test_a_utr_is_needed(self):
        self.earn(20)
        self.assertEqual(self.pay(utr='  ').status_code, 400)
        self.assertEqual(self.pay(amount='abc').status_code, 400)

    def test_the_influencers_dashboard_then_shows_it_paid(self):
        self.earn(20)
        self.pay()
        self.client.force_authenticate(self.inf_user)
        stats = self.client.get('/api/influencers/me/').json()['stats']
        self.assertEqual((stats['earned'], stats['paid'], stats['owed']),
                         ('100.00', '100.00', '0.00'))


class PaidWhatsAppTests(AdminWorld, TestCase):
    """The influencer is told on WhatsApp when admin marks them paid."""

    def test_mark_paid_whatsapps_the_influencer_even_if_opted_out(self):
        from django.conf import settings
        from notifications.models import WhatsAppLog
        User.objects.filter(pk=self.inf_user.pk).update(whatsapp_opt_in=False)
        self.earn(20)
        self.assertEqual(self.pay().status_code, 200)
        self.send.assert_called_once()
        kw = self.send.call_args.kwargs
        self.assertEqual(kw['to_mobile'], '9333300001')
        self.assertEqual(kw['template_name'], settings.WHATSAPP_TEMPLATE_INFLUENCER_PAYOUT)
        self.assertEqual(kw['params'],
                         ['Insta', '100.00', '20', 'STAR5', 'UPI star@okaxis', 'UTR123'])
        log = WhatsAppLog.objects.get(event_type='influencer_payout')
        self.assertEqual((log.status, log.wa_message_id), ('sent', 'wamid.1'))

    def test_bank_only_names_the_account_ending_never_the_ifsc(self):
        from notifications.whatsapp import _paid_to
        self.inf.upi_id = ''
        self.inf.bank_details = 'Ravi Kumar, A/c 123456789012, IFSC SBIN0001234'
        self.assertEqual(_paid_to(self.inf), 'bank account ending 9012')
        self.inf.bank_details = 'IFSC SBIN0001234, call me'
        self.assertEqual(_paid_to(self.inf), 'your bank account')

    def test_a_refused_payment_sends_nothing(self):
        self.earn(21)
        self.assertEqual(self.pay(amount='100.00').status_code, 409)
        self.send.assert_not_called()

    def test_a_failed_or_crashing_send_never_undoes_the_payment(self):
        from notifications.models import WhatsAppLog
        self.earn(20)
        self.send.return_value = {'success': False, 'message_id': None, 'error': 'not approved'}
        self.assertEqual(self.pay().status_code, 200)
        self.assertEqual(WhatsAppLog.objects.get(event_type='influencer_payout').status, 'failed')
        self.earn(20)
        self.send.side_effect = RuntimeError('graph down')
        self.assertEqual(self.pay(utr='UTR2').status_code, 200)
        self.assertFalse(InfluencerCommission.objects.filter(paid_at__isnull=True).exists())
