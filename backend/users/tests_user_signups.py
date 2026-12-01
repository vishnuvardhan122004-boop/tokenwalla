"""
Admin User Management: who signed up when, how many of them booked, and how
many used an influencer's promo code (ROADMAP 87b). GET /api/auth/users/ takes
?joined=today|yesterday|7d|month and ?role=, and adds `summary`, plus
`date_joined` and `promo_count` on each row. Also: an admin can't be blocked.

Run:  python manage.py test users.tests_user_signups
"""
from datetime import datetime, time, timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from influencers.models import Influencer
from payments.models import Payment

User = get_user_model()


def noon(day):
    return timezone.make_aware(datetime.combine(day, time(12, 0)))


def pin_to_mid_month(test):
    """Pin the clock to noon IST on the 15th of this month, so today, yesterday,
    the 1st and last month are four different days. On the real 1st they are
    not, and these tests failed every 1st of the month."""
    noon15 = timezone.make_aware(datetime.combine(timezone.localdate().replace(day=15), time(12)))
    patcher = mock.patch('django.utils.timezone.now', return_value=noon15)
    patcher.start()
    test.addCleanup(patcher.stop)


class SignupFilterTests(TestCase):
    def setUp(self):
        pin_to_mid_month(self)
        today = timezone.localdate()
        self.today = today
        self.n = 0
        self.admin = self.user('admin', today - timedelta(days=400))
        self.t1 = self.user('patient', today)
        self.t2 = self.user('patient', today)
        self.h1 = self.user('hospital', today)
        self.y1 = self.user('patient', today - timedelta(days=1))
        self.w1 = self.user('patient', today - timedelta(days=6))
        self.old = self.user('patient', today - timedelta(days=8))
        self.month_start = self.user('shop', today.replace(day=1))
        self.last_month = self.user('patient', today.replace(day=1) - timedelta(days=1))

        hospital = Hospital.objects.create(name='Signup Clinic', city='Hyd', mobile='9355800001',
                                           password='x', status='active')
        self.doctor = Doctor.objects.create(hospital=hospital, name='Dr Signup', specialization='GP',
                                            mobile='9355800002', fee=200, slots=['09:00 AM'])
        self.hospital = hospital
        code_owner = self.user('patient', today - timedelta(days=30))
        self.inf = Influencer.objects.create(user=code_owner, code='RAVI5', instagram_id='ravi',
                                             status=Influencer.ACTIVE)
        # t1: two bookings, one with the code; t2: one booking, no code; y1: one with the code,
        # cancelled (still counts, like booking_count).
        self.book(self.t1, promo=True)
        self.book(self.t1)
        self.book(self.t2)
        self.book(self.y1, promo=True, status='CANCELLED')

        self.client = APIClient()
        self.client.force_authenticate(self.admin)

    def user(self, role, joined):
        self.n += 1
        mobile = f'93558{self.n:05d}'
        u = User.objects.create(username=mobile, mobile=mobile, role=role)
        User.objects.filter(pk=u.pk).update(date_joined=noon(joined))
        return u

    def book(self, user, promo=False, status='CONFIRMED'):
        self.n += 1
        b = Booking.objects.create(user=user, doctor=self.doctor, hospital=self.hospital,
                                   date=self.today, slot='09:00 AM', token=f'TW-SU-{self.n}',
                                   status=status, amount=26)
        Payment.objects.create(booking=b, order_id=f'order_su_{self.n}', payment_id=f'pay_su_{self.n}',
                               amount=26, status=Payment.PAID,
                               influencer=self.inf if promo else None)

    def get(self, **params):
        r = self.client.get('/api/auth/users/', params)
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()

    def ids(self, data):
        return {row['id'] for row in data['results']}

    def test_today(self):
        data = self.get(joined='today')
        self.assertEqual(self.ids(data), {self.t1.id, self.t2.id, self.h1.id})
        self.assertEqual(data['summary']['registered'], 3)

    def test_yesterday_is_only_yesterday(self):
        self.assertEqual(self.ids(self.get(joined='yesterday')), {self.y1.id})

    def test_last_7_days_includes_today_and_six_days_back_not_eight(self):
        ids = self.ids(self.get(joined='7d'))
        self.assertTrue({self.t1.id, self.y1.id, self.w1.id} <= ids)
        self.assertNotIn(self.old.id, ids)

    def test_this_month_starts_on_the_first(self):
        ids = self.ids(self.get(joined='month'))
        self.assertIn(self.month_start.id, ids)
        self.assertNotIn(self.last_month.id, ids)

    def test_no_period_is_everyone(self):
        data = self.get()
        self.assertEqual(data['summary']['registered'], User.objects.count())
        self.assertIn(self.old.id, self.ids(data))

    def test_summary_counts_booked_and_promo_over_the_period(self):
        s = self.get(joined='today')['summary']
        self.assertEqual(s['booked'], 2)          # t1, t2; h1 never booked
        self.assertEqual(s['promo_users'], 1)     # t1
        self.assertEqual(s['promo_bookings'], 1)
        self.assertEqual(s['by_role'], {'patient': 2, 'hospital': 1})

    def test_role_narrows_the_list_and_summary_but_not_by_role(self):
        data = self.get(joined='today', role='hospital')
        self.assertEqual(self.ids(data), {self.h1.id})
        self.assertEqual(data['summary']['registered'], 1)
        self.assertEqual(data['summary']['booked'], 0)
        self.assertEqual(data['summary']['by_role'], {'patient': 2, 'hospital': 1})

    def test_each_row_has_its_promo_count_and_join_date(self):
        rows = {r['id']: r for r in self.get(joined='7d')['results']}
        self.assertEqual(rows[self.t1.id]['promo_count'], 1)
        self.assertEqual(rows[self.t1.id]['booking_count'], 2)
        self.assertEqual(rows[self.t2.id]['promo_count'], 0)
        self.assertEqual(rows[self.y1.id]['promo_count'], 1)   # cancelled still counts
        self.assertEqual(rows[self.y1.id]['date_joined'][:10],
                         str(self.today - timedelta(days=1)))

    def test_summary_is_not_cut_by_the_page(self):
        data = self.get(page_size=1)
        self.assertEqual(len(data['results']), 1)
        self.assertEqual(data['summary']['registered'], User.objects.count())


class AdminCannotBeBlockedTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create(username='9355809001', mobile='9355809001', role='admin')
        self.other_admin = User.objects.create(username='9355809002', mobile='9355809002', role='admin')
        self.patient = User.objects.create(username='9355809003', mobile='9355809003', role='patient')
        self.client = APIClient()
        self.client.force_authenticate(self.admin)

    def block(self, user, status='blocked'):
        return self.client.patch(f'/api/auth/users/{user.id}/block/', {'status': status}, format='json')

    def test_an_admin_cannot_be_blocked_not_even_yourself(self):
        for u in (self.admin, self.other_admin):
            r = self.block(u)
            self.assertEqual(r.status_code, 400, r.content)
            u.refresh_from_db()
            self.assertEqual(u.status, 'active')

    def test_a_patient_still_can(self):
        self.assertEqual(self.block(self.patient).status_code, 200)
        self.patient.refresh_from_db()
        self.assertEqual(self.patient.status, 'blocked')
