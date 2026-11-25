"""
An influencer changes their own promo code (2026-11-25, Vishnu's calls): any
time, live at once, pending or approved. The old code keeps working for them
and is never anyone else's. Uses and commissions follow the influencer, so a
change resets nothing.

Run:  python manage.py test influencers.tests_change_code
"""
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from influencers.models import Influencer, InfluencerOldCode
from influencers.tests import World, User
from influencers.utils import make_code
from payments.models import Payment

ORDER = 'payments.views.create_order'


@override_settings(INFLUENCER_CODES_ENABLED=True)
@mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
@mock.patch('bookings.views._whatsapp_async', lambda *a, **k: None)
class ChangeCodeTests(World, TestCase):
    def setUp(self):
        super().setUp()
        self.me = APIClient()
        self.me.force_authenticate(self.inf_user)

    def change(self, code, client=None):
        return (client or self.me).post('/api/influencers/me/code/', {'code': code},
                                        format='json')

    def check(self, code):
        return self.client.post('/api/influencers/check-code/', {'code': code}, format='json')

    def test_an_approved_influencer_changes_it_and_it_is_live_at_once(self):
        r = self.change(' sita 2026 ')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual((r.json()['code'], r.json()['old_codes']), ('SITA2026', ['STAR5']))
        self.inf.refresh_from_db()
        self.assertEqual(self.inf.code, 'SITA2026')
        self.assertEqual(self.check('sita2026').json()['code'], 'SITA2026')

    @mock.patch(ORDER, return_value={'order_id': 'o', 'key': 'k'})
    def test_the_old_code_still_gives_five_off_and_credits_the_same_person(self, mock_create):
        self.change('SITA2026')
        r = self.check('star5')
        self.assertEqual((r.status_code, r.json()['valid'], r.json()['code']),
                         (200, True, 'SITA2026'))
        o = self.order(promoCode='STAR5')
        self.assertEqual((o.status_code, o.json()['amount']), (200, '21.00'))
        self.assertEqual(mock_create.call_args.kwargs['tags']['influencer'], str(self.inf.id))

    def test_an_order_paid_before_the_change_still_books_for_them(self):
        self.change('SITA2026')
        r = self.verify()
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(Payment.objects.get(payment_id='pay_promo1').influencer, self.inf)

    @override_settings(INFLUENCER_CODE_USES=2)
    @mock.patch(ORDER, return_value={'order_id': 'o', 'key': 'k'})
    def test_a_patients_uses_carry_over_to_the_new_code(self, _):
        for n in range(2):
            b = Booking.objects.create(user=self.patient, doctor=self.doctor,
                                       hospital=self.hospital, date=timezone.localdate(),
                                       slot='10:00 AM', status=Booking.COMPLETED, token=f'TW-U{n}')
            Payment.objects.create(booking=b, order_id=f'o{n}', amount=2100,
                                   status=Payment.PAID, influencer=self.inf)
        self.change('SITA2026')
        r = self.order(promoCode='SITA2026')
        self.assertEqual((r.status_code, r.json()['code']), (400, 'promo_used_up'))

    def test_the_rules_refuse_in_plain_english_and_change_nothing(self):
        other = Influencer.objects.create(
            user=User.objects.create(username='9333300002', mobile='9333300002', role='patient'),
            instagram_id='other', code='RAVI10', status=Influencer.ACTIVE)
        InfluencerOldCode.objects.create(influencer=other, code='RAVIOLD')
        cases = {
            'AB': 'Use 4 to 12 letters and numbers, no spaces or symbols.',
            'THIRTEENCHARS': 'Use 4 to 12 letters and numbers, no spaces or symbols.',
            'SITA-5': 'Use 4 to 12 letters and numbers, no spaces or symbols.',
            'star5': 'That is already your code.',
            'FREE50': 'This code is not allowed. Please choose another.',
            'TOKENWALLA1': 'This code is not allowed. Please choose another.',
            'DRDOCTOR': 'This code is not allowed. Please choose another.',
            'ravi10': 'This code is taken. Please choose another.',
            'RAVIOLD': 'This code is taken. Please choose another.',   # someone's old code
        }
        for code, message in cases.items():
            r = self.change(code)
            self.assertEqual((r.status_code, r.json()['message']), (400, message), code)
        self.inf.refresh_from_db()
        self.assertEqual(self.inf.code, 'STAR5')
        self.assertFalse(self.inf.old_codes.exists())

    def test_any_number_of_changes_and_an_old_code_can_be_taken_back(self):
        for code in ('SITA1', 'SITA2', 'STAR5'):
            self.assertEqual(self.change(code).status_code, 200, code)
        self.inf.refresh_from_db()
        self.assertEqual(self.inf.code, 'STAR5')
        self.assertEqual(sorted(self.inf.old_codes.values_list('code', flat=True)),
                         ['SITA1', 'SITA2'])
        for code in ('star5', 'sita1', 'sita2'):
            self.assertEqual(self.check(code).status_code, 200, code)

    def test_a_pending_influencer_may_change_it_a_rejected_one_may_not(self):
        self.inf.status = Influencer.PENDING
        self.inf.save()
        self.assertEqual(self.change('SITA1').status_code, 200)
        self.assertEqual(self.check('sita1').json()['code'], 'promo_invalid')  # not approved yet
        self.inf.status = Influencer.REJECTED
        self.inf.save()
        r = self.change('SITA2')
        self.assertEqual(r.status_code, 403)
        # A rejected influencer's old code stops working too.
        self.assertEqual(self.check('star5').json()['code'], 'promo_invalid')

    def test_it_needs_a_login_and_an_application(self):
        self.assertIn(self.change('SITA1', APIClient()).status_code, (401, 403))
        r = self.change('SITA1', self.client)          # Sita never applied
        self.assertEqual(r.status_code, 404)

    def test_a_new_influencer_is_never_given_someone_elses_old_code(self):
        InfluencerOldCode.objects.create(influencer=self.inf, code='OLDSTAR')
        self.assertNotEqual(make_code('oldstar'), 'OLDSTAR')

    def test_me_lists_the_old_codes(self):
        self.change('SITA1')
        self.change('SITA2')
        self.assertEqual(self.me.get('/api/influencers/me/').json()['old_codes'],
                         ['SITA1', 'STAR5'])

    def test_admin_list_shows_the_old_codes(self):
        self.change('SITA2026')
        admin = User.objects.create(username='9000000001', mobile='9000000001', role='admin')
        c = APIClient()
        c.force_authenticate(admin)
        row = c.get('/api/influencers/list/').json()['results'][0]
        self.assertEqual((row['code'], row['old_codes']), ('SITA2026', ['STAR5']))
