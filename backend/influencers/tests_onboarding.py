"""
Influencer registration and dashboard data (ROADMAP 81, slice 2).

Run:  python manage.py test influencers.tests_onboarding
"""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from influencers.models import Influencer, InfluencerCommission
from influencers.utils import make_code
from payments.models import Payment, Refund

User = get_user_model()
GOOD = {'name': 'Insta Star', 'mobile': '9555500001', 'password': 'Sunrise123',
        'otp_token': 'tok', 'instagram_id': '@insta_star', 'upi_id': 'star@okaxis'}


class RegisterTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def post(self, **over):
        body = {**GOOD, **over}
        return self.client.post('/api/influencers/register/', body, format='json')

    def proof(self, ok=True):
        return mock.patch('influencers.views.check_otp_proof', return_value=ok)

    def test_a_new_person_becomes_a_patient_with_a_pending_profile_and_a_code(self):
        with self.proof():
            r = self.post()
        self.assertEqual(r.status_code, 201, r.content)
        user = User.objects.get(mobile='9555500001')
        self.assertEqual(user.role, 'patient')       # can still book like any patient
        inf = Influencer.objects.get(user=user)
        self.assertEqual((inf.status, inf.code, inf.instagram_id, inf.upi_id),
                         (Influencer.PENDING, 'INSTASTAR', 'insta_star', 'star@okaxis'))

    def test_no_otp_proof_no_account(self):
        with self.proof(False):
            r = self.post()
        self.assertEqual(r.status_code, 400)
        self.assertFalse(User.objects.filter(mobile='9555500001').exists())

    def test_a_number_that_already_has_an_account_is_told_to_log_in(self):
        User.objects.create(username='9555500001', mobile='9555500001', role='patient')
        with self.proof():
            r = self.post()
        self.assertEqual((r.status_code, r.json()['code']), (400, 'account_exists'))
        self.assertFalse(Influencer.objects.exists())

    def test_bad_details_are_refused_in_plain_english_and_save_nothing(self):
        for over, text in (({'instagram_id': 'no spaces allowed'}, 'Instagram ID'),
                           ({'upi_id': 'notupi'}, 'UPI ID'),
                           ({'upi_id': '', 'bank_details': ''}, 'UPI ID or your bank')):
            with self.proof():
                r = self.post(**over)
            self.assertEqual(r.status_code, 400, over)
            self.assertIn(text, r.json()['message'])
        with self.proof():
            self.assertEqual(self.post(password='abc').status_code, 400)
        self.assertFalse(User.objects.filter(mobile='9555500001').exists())

    def test_bank_details_alone_are_enough(self):
        with self.proof():
            r = self.post(upi_id='', bank_details='Insta Star, 1234567890, SBIN0001')
        self.assertEqual(r.status_code, 201, r.content)

    def test_two_people_with_the_same_handle_get_different_codes(self):
        owner = User.objects.create(username='9000000009', mobile='9000000009', role='patient')
        Influencer.objects.create(user=owner, instagram_id='insta_star', code='INSTASTAR')
        with self.proof():
            self.assertEqual(self.post().status_code, 201)
        code = Influencer.objects.get(user__mobile='9555500001').code
        self.assertNotEqual(code, 'INSTASTAR')
        self.assertTrue(code.startswith('INSTASTAR'[:9]))

    def test_make_code_is_upper_alphanumeric_and_never_empty(self):
        self.assertEqual(make_code('@a.b_c'), 'ABC')
        self.assertEqual(make_code('....'), 'TW')


class ApplyAndMeTests(TestCase):
    def setUp(self):
        cache.clear()
        self.patient = User.objects.create(username='9222200001', mobile='9222200001',
                                           first_name='Sita', role='patient')
        self.client = APIClient()
        self.client.force_authenticate(self.patient)
        self.body = {'instagram_id': 'sita.reels', 'upi_id': 'sita@oksbi'}

    def test_a_logged_in_patient_applies_once(self):
        r = self.client.post('/api/influencers/apply/', self.body, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        inf = Influencer.objects.get(user=self.patient)
        self.assertEqual((inf.status, inf.code), (Influencer.PENDING, 'SITAREELS'))
        again = self.client.post('/api/influencers/apply/', self.body, format='json')
        self.assertEqual(again.status_code, 400)
        self.assertEqual(Influencer.objects.count(), 1)

    def test_only_a_patient_may_apply_and_login_is_needed(self):
        shop = User.objects.create(username='9111100001', mobile='9111100001', role='shop')
        self.client.force_authenticate(shop)
        self.assertEqual(self.client.post('/api/influencers/apply/', self.body,
                                          format='json').status_code, 403)
        self.client.force_authenticate(None)
        self.assertIn(self.client.post('/api/influencers/apply/', self.body,
                                       format='json').status_code, (401, 403))

    def test_me_before_applying(self):
        self.assertEqual(self.client.get('/api/influencers/me/').json(), {'registered': False})

    @override_settings(INFLUENCER_CODES_ENABLED=True)
    def test_me_shows_code_status_and_the_numbers_from_the_commission_rows(self):
        hospital = Hospital.objects.create(name='A', city='H', mobile='9000000002', password='x')
        doctor = Doctor.objects.create(hospital=hospital, name='Dr', specialization='GP',
                                       mobile='9000000003', fee=200, slots=['09:00 AM'])
        inf = Influencer.objects.create(user=self.patient, instagram_id='sita.reels',
                                        code='SITA5', status=Influencer.ACTIVE)
        other = User.objects.create(username='9444400001', mobile='9444400001',
                                    first_name='Secret', role='patient')
        today = timezone.localdate()

        def book(status, paid=True, **kw):
            b = Booking.objects.create(user=other, doctor=doctor, hospital=hospital,
                                       date=today, slot='09:00 AM', status=status,
                                       token=Booking.objects.count() + 1, **kw)
            Payment.objects.create(booking=b, order_id='o', payment_id=f'p{b.id}', amount=20,
                                   final_amount=Decimal('20.37'), influencer=inf,
                                   status=Payment.PAID)
            return b
        done = book(Booking.COMPLETED)
        InfluencerCommission.objects.create(influencer=inf, booking=done, amount=Decimal('5.00'))
        InfluencerCommission.objects.create(
            influencer=inf, booking=book(Booking.COMPLETED), amount=Decimal('5.00'),
            paid_at=timezone.now(), utr='U1')
        book(Booking.CONFIRMED)
        book(Booking.CANCELLED)

        d = self.client.get('/api/influencers/me/').json()
        self.assertEqual((d['registered'], d['status'], d['code'], d['codes_live']),
                         (True, 'active', 'SITA5', True))
        self.assertEqual(d['stats'], {'bookings': 3, 'completed': 2, 'waiting': 1,
                                      'coming': '5.00',
                                      'earned': '10.00', 'paid': '5.00', 'owed': '5.00'})
        self.assertEqual((d['commission'], d['min_payout'], d['code_uses']), ('5.00', '100.00', 5))
        # Never a patient's name, number or doctor.
        self.assertTrue(all(set(r) == {'date', 'status', 'earned'} for r in d['recent']))
        self.assertNotIn('Secret', str(d))
        self.assertNotIn('9444400001', str(d))

    def test_coming_is_rupees_for_visits_that_can_still_earn(self):
        """Booked, or completed and not yet ledgered by the nightly run: ₹5 each.
        A no-show, a cancelled, a refunded or an already-ledgered one: nothing."""
        hospital = Hospital.objects.create(name='A', city='H', mobile='9000000002', password='x')
        doctor = Doctor.objects.create(hospital=hospital, name='Dr', specialization='GP',
                                       mobile='9000000003', fee=200, slots=['09:00 AM'])
        inf = Influencer.objects.create(user=self.patient, instagram_id='sita.reels',
                                        code='SITA5', status=Influencer.ACTIVE)
        other = User.objects.create(username='9444400002', mobile='9444400002', role='patient')

        def book(status):
            b = Booking.objects.create(user=other, doctor=doctor, hospital=hospital,
                                       date=timezone.localdate(), slot='09:00 AM', status=status,
                                       token=Booking.objects.count() + 1)
            p = Payment.objects.create(booking=b, order_id='o', payment_id=f'p{b.id}', amount=20,
                                       final_amount=Decimal('20.37'), influencer=inf,
                                       status=Payment.PAID)
            return b, p
        book(Booking.CONFIRMED)
        book(Booking.COMPLETED)                       # done today, nightly run not yet
        book(Booking.NO_SHOW)
        book(Booking.CANCELLED)
        _, refunded = book(Booking.CONFIRMED)
        Refund.objects.create(payment=refunded, refund_percentage=Decimal('1.00'),
                              doctor_loss=0, platform_loss=0)
        ledgered, _ = book(Booking.COMPLETED)
        InfluencerCommission.objects.create(influencer=inf, booking=ledgered, amount=Decimal('5.00'))

        stats = self.client.get('/api/influencers/me/').json()['stats']
        self.assertEqual((stats['coming'], stats['earned']), ('10.00', '5.00'))

    def test_login_says_who_is_an_influencer(self):
        """The website menu shows Partner dashboard from this; any status counts."""
        self.patient.set_password('Sunrise123')
        self.patient.save()
        login = lambda: APIClient().post('/api/auth/login/', {'mobile': '9222200001',
                                         'password': 'Sunrise123'}, format='json').json()['user']
        self.assertFalse(login()['is_influencer'])
        Influencer.objects.create(user=self.patient, instagram_id='sita.reels', code='SITA5')
        self.assertTrue(login()['is_influencer'])

    def test_patch_changes_only_where_they_are_paid(self):
        inf = Influencer.objects.create(user=self.patient, instagram_id='sita.reels',
                                        code='SITA5', upi_id='old@oksbi')
        r = self.client.patch('/api/influencers/me/',
                              {'upi_id': 'new@oksbi', 'instagram_id': 'hijack', 'code': 'X'},
                              format='json')
        self.assertEqual(r.status_code, 200, r.content)
        inf.refresh_from_db()
        self.assertEqual((inf.upi_id, inf.instagram_id, inf.code),
                         ('new@oksbi', 'sita.reels', 'SITA5'))
        bad = self.client.patch('/api/influencers/me/', {'upi_id': '', 'bank_details': ''},
                                format='json')
        self.assertEqual(bad.status_code, 400)
