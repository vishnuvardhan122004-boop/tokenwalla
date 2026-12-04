"""The hospital TV screen (ROADMAP 104, slice 1): /api/hospitals/tv/<key>/.

What must hold: a key shows only its own hospital; numbers and doctor names
only, never a patient's name, mobile, age or booking id; the next numbers come
in the queue's own order; a new key kills the old one; a bad key is a 404.

Run:  python manage.py test hospitals.tests_tv
"""
import json
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor, DoctorLeave
from hospitals.models import Hospital

User = get_user_model()
TODAY = timezone.localdate()
PIN = (13.8283, 77.4930)


class TvScreenTests(TestCase):
    def setUp(self):
        cache.clear()
        self.h = Hospital.objects.create(name='Sri Sarwodhaya', city='Hindupur', mobile='9000000951',
                                         password='x', status='active', latitude=PIN[0], longitude=PIN[1],
                                         self_checkin_enabled=True)
        self.other = Hospital.objects.create(name='Other', city='Hindupur', mobile='9000000952',
                                             password='x', status='active')
        self.doctor = Doctor.objects.create(hospital=self.h, name='Anita Rao', specialization='Ortho',
                                            mobile='9000000953', fee=300, slots=['09:00 AM', '10:00 AM'])
        self.user = User.objects.create(username='9876500031', mobile='9876500031', first_name='Secret Name',
                                        role='patient')
        self.hospital_user = User.objects.create(username='desk', mobile='9000000954', role='hospital',
                                                 last_name=str(self.h.id))
        self.client = APIClient()
        self.keyed = APIClient()
        self.keyed.force_authenticate(self.hospital_user)
        self.key = self.keyed.post(f'/api/hospitals/{self.h.id}/tv-key/').data['tv_key']
        self.h.refresh_from_db()    # carry the key, so a later save() of self.h doesn't wipe it

    def booking(self, n, slot='09:00 AM', status=Booking.CONFIRMED, doctor=None, **kw):
        return Booking.objects.create(user=self.user, doctor=doctor or self.doctor, hospital=self.h,
                                      date=kw.pop('date', TODAY), slot=slot, token=f'TW-10000{n}-AAAA0{n}',
                                      status=status, patient_age=40, **kw)

    def get(self, key=None):
        return self.client.get(f'/api/hospitals/tv/{key or self.key}/')

    # ── the key ─────────────────────────────────────────────────────────────
    def test_a_bad_key_is_a_404_in_plain_words(self):
        r = self.get('nope')
        self.assertEqual((r.status_code, r.data['message']), (404, 'This TV link is no longer active.'))

    def test_a_new_key_kills_the_old_one(self):
        new = self.keyed.post(f'/api/hospitals/{self.h.id}/tv-key/').data['tv_key']
        self.assertNotEqual(new, self.key)
        self.assertEqual(self.get().status_code, 404)
        self.assertEqual(self.get(new).status_code, 200)

    def test_only_the_hospital_or_an_admin_manages_its_key(self):
        url = f'/api/hospitals/{self.other.id}/tv-key/'
        self.assertEqual(self.keyed.get(url).status_code, 403)       # another hospital's desk
        self.assertEqual(self.keyed.post(url).status_code, 403)
        self.assertEqual(self.client.get(url).status_code, 401)      # signed out
        patient = APIClient()
        patient.force_authenticate(self.user)
        self.assertEqual(patient.post(f'/api/hospitals/{self.h.id}/tv-key/').status_code, 403)
        admin = APIClient()
        admin.force_authenticate(User.objects.create(username='adm', mobile='9000000955', role='admin'))
        self.assertEqual(admin.post(url).status_code, 200)
        self.assertEqual(self.keyed.get(f'/api/hospitals/{self.h.id}/tv-key/').data['tv_key'], self.key)

    def test_the_key_is_not_in_the_public_hospital_page(self):
        self.assertNotIn(self.key, json.dumps(self.client.get(f'/api/hospitals/{self.h.id}/').data))
        self.assertNotIn(self.key, json.dumps(self.client.get('/api/hospitals/').data))

    def test_a_pending_hospital_has_no_screen(self):
        self.h.status = 'pending'
        self.h.save()
        self.assertEqual(self.get().status_code, 404)

    # ── what it shows ───────────────────────────────────────────────────────
    def test_shows_only_its_own_hospital(self):
        theirs = Doctor.objects.create(hospital=self.other, name='Not Ours', mobile='9000000956', fee=1)
        Booking.objects.create(user=self.user, doctor=theirs, hospital=self.other, date=TODAY,
                               slot='09:00 AM', token='TW-1-OTHER1', status=Booking.CONFIRMED)
        r = self.get()
        self.assertEqual(r.data['hospital'], {'name': 'Sri Sarwodhaya', 'city': 'Hindupur'})
        self.assertEqual([d['name'] for d in r.data['doctors']], ['Anita Rao'])
        self.assertNotIn('OTHER1', json.dumps(r.data))

    def test_numbers_only_no_names_mobiles_ages_or_ids(self):
        b = self.booking(1, status=Booking.IN_PROGRESS)
        self.booking(2)
        body = json.dumps(self.get().data)
        for secret in ('Secret Name', '9876500031', 'patient', str(b.token), '"id"', 'age', 'mobile', 'user'):
            self.assertNotIn(secret, body, secret)

    def test_now_calling_and_next_numbers_follow_the_queue_order(self):
        self.booking(1, status=Booking.IN_PROGRESS)
        late = self.booking(2, slot='10:00 AM')
        first = self.booking(3, slot='09:00 AM')
        prio = self.booking(4, slot='09:00 AM', is_priority=True)
        d = self.get().data['doctors'][0]
        self.assertEqual(d['now_calling'], 'AAAA01')
        # Slot time, then priority first, then who booked first: the queue's own rule.
        self.assertEqual(d['next'], ['AAAA04', 'AAAA03', 'AAAA02'])
        self.assertEqual((first.slot, late.slot, prio.is_priority), ('09:00 AM', '10:00 AM', True))
        self.assertEqual(d['waiting'], 3)

    def test_only_five_next_numbers_are_shown_but_all_are_counted(self):
        for n in range(1, 9):
            self.booking(n)
        d = self.get().data['doctors'][0]
        self.assertEqual((len(d['next']), d['waiting']), (5, 8))

    def test_other_days_holds_completed_and_cancelled_are_left_out(self):
        self.booking(1, date=TODAY + timedelta(days=1))
        self.booking(2, status=Booking.ON_HOLD)
        self.booking(3, status=Booking.COMPLETED)
        self.booking(4, status=Booking.CANCELLED)
        self.booking(5)
        d = self.get().data['doctors'][0]
        self.assertEqual((d['now_calling'], d['next']), (None, ['AAAA05']))

    def test_doctors_who_are_off_or_on_leave_have_no_column(self):
        Doctor.objects.create(hospital=self.h, name='Off', mobile='9000000957', fee=1, available=False)
        leave = Doctor.objects.create(hospital=self.h, name='Leave', mobile='9000000958', fee=1)
        DoctorLeave.objects.create(doctor=leave, date=TODAY)
        self.assertEqual([d['name'] for d in self.get().data['doctors']], ['Anita Rao'])

    # ── the QR ──────────────────────────────────────────────────────────────
    @override_settings(SELF_CHECKIN='optional')
    def test_the_check_in_target_shows_only_while_it_is_open(self):
        r = self.get()
        self.assertEqual((r.data['self_checkin_open'], r.data['checkin_path']), (True, f'/checkin/{self.h.id}'))
        self.h.self_checkin_enabled = False
        self.h.save()
        r = self.get()
        self.assertEqual((r.data['self_checkin_open'], r.data['checkin_path']), (False, ''))

    @override_settings(SELF_CHECKIN='on')
    def test_no_map_pin_closes_it_on_the_tv_too(self):
        self.h.latitude = self.h.longitude = None
        self.h.save()
        self.assertFalse(self.get().data['self_checkin_open'])

    def test_it_is_not_cached_and_is_throttled(self):
        self.assertEqual(self.get()['Cache-Control'], 'no-store')
        from hospitals.tv import TvScreenThrottle
        self.assertEqual(TvScreenThrottle.scope, 'tv_screen')
