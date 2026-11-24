"""Share my queue (ROADMAP 84): a link family can watch without logging in.

What must hold:
- the public page returns only the listed fields: never the patient's name,
  mobile, token or money;
- a tampered key, a reschedule, or a finished/past visit reads as done;
- the queue number shows only once the desk works through TokenWalla today;
- My Bookings gives the payer a key for their own active visit only: never a
  shop booking, a book-for-someone-else row or a shared viewer's row.

Run:  python manage.py test bookings.tests_queue_live
"""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core import signing
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from bookings.serializers import LIVE_SALT, live_key_for
from doctors.models import Doctor
from hospitals.models import Hospital

User = get_user_model()
TODAY = timezone.localdate()
FIELDS = {'provider_name', 'provider_kind', 'hospital_name', 'city', 'date', 'slot', 'doctor_id',
          'scan_id', 'queue_position', 'delay_minutes', 'delay_reason', 'state'}


class QueueLiveTests(TestCase):
    def setUp(self):
        cache.clear()   # its own throttle scope; keep earlier tests' counts out
        self.hospital = Hospital.objects.create(name='City Care', city='Hindupur', mobile='9000001001',
                                                password='x', status='active')
        self.doctor = Doctor.objects.create(hospital=self.hospital, name='Anita Rao', mobile='9000001002',
                                            fee=300, slots=['09:00 AM', '10:00 AM'], max_per_slot=5)
        self.me = User.objects.create(username='me', mobile='9876500021', first_name='Ravi', role='patient')
        self.client = APIClient()
        self.n = 0

    def book(self, user=None, status=Booking.CONFIRMED, date=TODAY, slot='09:00 AM', **kw):
        self.n += 1
        if user is None:
            user = User.objects.create(username=f'p{self.n}', mobile=f'98765011{self.n:02d}', role='patient')
        return Booking.objects.create(user=user, doctor=self.doctor, hospital=self.hospital, date=date,
                                      slot=slot, token=f'TW-{self.n}', status=status, queue_access=True, **kw)

    def live(self, booking_or_key):
        key = booking_or_key if isinstance(booking_or_key, str) else live_key_for(booking_or_key)
        return self.client.get(f'/api/bookings/live/{key}/')

    # ── the public page ────────────────────────────────────────────────────
    def test_only_the_listed_fields_and_nothing_about_the_patient(self):
        b = self.book(user=self.me)
        r = self.live(b)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(set(r.data), FIELDS)
        text = str(r.data)
        for secret in ('Ravi', '9876500021', b.token):
            self.assertNotIn(secret, text)
        self.assertEqual(r['Cache-Control'], 'no-store')

    def test_a_tampered_key_is_done(self):
        b = self.book(user=self.me)
        forged = signing.dumps({'b': b.pk, 'd': str(TODAY), 's': '09:00 AM'}, salt='other')
        self.assertEqual(self.live(forged).data, {'state': 'done'})
        self.assertEqual(self.live('rubbish').data, {'state': 'done'})

    def test_a_reschedule_kills_the_old_link(self):
        b = self.book(user=self.me)
        key = live_key_for(b)
        b.slot = '10:00 AM'
        b.save()
        self.assertEqual(self.live(key).data, {'state': 'done'})

    def test_no_number_until_the_desk_is_live_today(self):
        self.book()
        b = self.book(user=self.me)
        r = self.live(b)
        self.assertEqual((r.data['state'], r.data['queue_position']), ('waiting', None))
        self.book(status=Booking.COMPLETED)        # the desk has finished someone today
        self.assertEqual(self.live(b).data['queue_position'], 2)

    def test_with_the_doctor_and_held(self):
        self.assertEqual(self.live(self.book(status=Booking.IN_PROGRESS)).data['state'], 'with_doctor')
        self.assertEqual(self.live(self.book(status=Booking.ON_HOLD)).data['state'], 'on_hold')

    def test_finished_or_past_is_done(self):
        self.assertEqual(self.live(self.book(status=Booking.COMPLETED)).data['state'], 'done')
        stale = self.book(date=TODAY - timedelta(days=1))   # left CONFIRMED yesterday
        self.assertEqual(self.live(stale).data['state'], 'done')

    def test_a_later_date_is_upcoming_with_no_delay(self):
        self.doctor.running_delay_minutes = 30
        self.doctor.save()
        r = self.live(self.book(date=TODAY + timedelta(days=2)))
        self.assertEqual((r.data['state'], r.data['delay_minutes'], r.data['queue_position']),
                         ('upcoming', 0, None))

    def test_todays_delay_is_shown(self):
        self.doctor.running_delay_minutes = 20
        self.doctor.save()
        self.assertEqual(self.live(self.book()).data['delay_minutes'], 20)

    # ── who gets a key ─────────────────────────────────────────────────────
    def my_rows(self, user, **params):
        self.client.force_authenticate(user)
        body = self.client.get('/api/bookings/my/', params).json()
        rows = body['results'] if isinstance(body, dict) else body
        return {r['id']: r['live_key'] for r in rows}

    def test_my_own_active_visit_gets_a_key_that_opens_the_page(self):
        b = self.book(user=self.me)
        key = self.my_rows(self.me)[b.id]
        self.assertEqual(signing.loads(key, salt=LIVE_SALT)['b'], b.pk)   # keys differ per fetch
        self.client.force_authenticate(None)
        self.assertEqual(self.live(key).data['state'], 'waiting')

    def test_no_key_for_a_shop_booking_or_a_finished_one(self):
        shop = self.book(user=self.me, booked_by_shop=User.objects.create(
            username='shop', mobile='9876500023', role='shop'))
        done = self.book(user=self.me, status=Booking.COMPLETED)
        keys = self.my_rows(self.me)
        self.assertEqual((keys[shop.id], keys[done.id]), (None, None))

    def test_a_visit_booked_for_family_gets_a_key_and_the_page_shows_no_name(self):
        # Ravi books for Amma; Amma, at the clinic, is who needs the link.
        b = self.book(user=self.me, booked_for_name='Amma', booked_for_mobile='9876500022')
        key = self.my_rows(self.me)[b.id]
        self.assertIsNotNone(key)
        self.client.force_authenticate(None)
        r = self.live(key)
        self.assertEqual(r.data['state'], 'waiting')
        self.assertNotIn('Amma', str(r.data))
        self.assertNotIn('9876500022', str(r.data))

    def test_the_person_it_was_booked_for_sees_it_without_a_key(self):
        amma = User.objects.create(username='amma', mobile='9876500022', role='patient')
        b = self.book(user=self.me, booked_for_name='Amma', booked_for_mobile='9876500022')
        self.assertIsNone(self.my_rows(amma, shared=1)[b.id])

    def test_the_hospital_queue_never_carries_a_key(self):
        b = self.book(user=self.me)
        staff = User.objects.create(username='desk', mobile='9000001003', role='hospital',
                                    last_name=str(self.hospital.id))
        self.client.force_authenticate(staff)
        r = self.client.get(f'/api/bookings/queue/{self.hospital.id}/')
        self.assertEqual(r.status_code, 200, r.content)
        rows = [row for v in r.json().values() if isinstance(v, list) for row in v]
        self.assertIn(b.id, [row['id'] for row in rows])
        self.assertTrue(all(row.get('live_key') is None for row in rows))
