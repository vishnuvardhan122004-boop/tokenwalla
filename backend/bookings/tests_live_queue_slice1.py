"""Hospital live queue, slice 1 (ROADMAP 104): age, the 200 m check on self
check-in, and no self check-in without a map pin. No money anywhere here.

Run:  python manage.py test bookings.tests_live_queue_slice1
"""
from datetime import datetime, time, timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from bookings.utils import haversine_m
from doctors.models import Doctor
from hospitals.models import Hospital
from users.auth_views import issue_otp_token

User = get_user_model()
POST = '/api/bookings/self-checkin/'
TODAY = timezone.localdate()
TEN_AM = timezone.make_aware(datetime.combine(TODAY, time(10, 0)))
NEW = '9876500021'
PIN = (13.8283, 77.4930)


def north(metres):
    """The pin moved `metres` north (1 degree of latitude is about 111,195 m)."""
    return PIN[0] + metres / 111195.0


@override_settings(SELF_CHECKIN='on')
@mock.patch('django.utils.timezone.now', lambda: TEN_AM)
@mock.patch('bookings.views._whatsapp_async')
class SelfCheckinLocationAndAgeTests(TestCase):
    def setUp(self):
        cache.clear()
        self.hospital = Hospital.objects.create(
            name='Pinned', city='Hindupur', mobile='9000000931', password='x', status='active',
            latitude=PIN[0], longitude=PIN[1])
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Anita Rao', specialization='Ortho', mobile='9000000932',
            fee=300, max_per_slot=5, slots=['11:00 AM'])
        self.client = APIClient()

    def post(self, **body):
        if 'otp_token' not in body:
            body['otp_token'] = issue_otp_token(NEW)
        data = {'doctor_id': self.doctor.id, 'slot': '11:00 AM', 'mobile': NEW, 'name': 'Ravi Kumar',
                'lat': PIN[0], 'lng': PIN[1], **body}
        return self.client.post(POST, {k: v for k, v in data.items() if v is not ...}, format='json')

    # ── the 200 m check ─────────────────────────────────────────────────────
    def test_the_distance_is_right(self, wa):
        self.assertAlmostEqual(haversine_m(PIN[0], PIN[1], north(150), PIN[1]), 150, delta=1)
        self.assertEqual(haversine_m(PIN[0], PIN[1], PIN[0], PIN[1]), 0)

    def test_150_m_away_passes(self, wa):
        r = self.post(lat=north(150))
        self.assertEqual(r.status_code, 201, r.data)

    def test_beyond_200_m_is_refused_in_plain_words(self, wa):
        r = self.post(lat=north(250))
        self.assertEqual((r.status_code, r.data['code'], r.data['message']),
                         (403, 'too_far', 'Please scan this at the hospital.'))
        self.assertFalse(Booking.objects.exists())

    def test_no_location_is_refused(self, wa):
        for missing in ({'lat': ...}, {'lng': ...}, {'lat': ..., 'lng': ...}, {'lat': 'abc'}, {'lat': 999}):
            r = self.post(**missing)
            self.assertEqual((r.status_code, r.data['code']), (403, 'too_far'), missing)
        self.assertFalse(Booking.objects.exists())

    def test_a_refusal_does_not_spend_the_otp(self, wa):
        proof = issue_otp_token(NEW)
        self.assertEqual(self.post(otp_token=proof, lat=north(900)).status_code, 403)
        self.assertEqual(self.post(otp_token=proof).status_code, 201)

    def test_no_map_pin_means_no_self_checkin(self, wa):
        self.hospital.latitude = self.hospital.longitude = None
        self.hospital.save()
        info = self.client.get(f'{POST}{self.hospital.id}/')
        self.assertEqual((info.data['enabled'], info.data['doctors']), (False, []))
        r = self.post()
        self.assertEqual((r.status_code, r.data['code']), (409, 'paused'))
        self.assertFalse(Booking.objects.exists())

    # ── age ─────────────────────────────────────────────────────────────────
    def test_age_is_saved(self, wa):
        self.assertEqual(self.post(patient_age=34).status_code, 201)
        self.assertEqual(Booking.objects.get().patient_age, 34)

    def test_age_is_optional(self, wa):
        for blank in ({'patient_age': ...}, {'patient_age': ''}, {'patient_age': None}):
            Booking.objects.all().delete()
            self.assertEqual(self.post(**blank).status_code, 201, blank)
            self.assertIsNone(Booking.objects.get().patient_age)

    def test_age_out_of_range_or_not_a_number_is_refused(self, wa):
        for bad in (-1, 121, 'abc', '12.5', True):
            r = self.post(patient_age=bad)
            self.assertEqual(r.status_code, 400, bad)
        self.assertFalse(Booking.objects.exists())

    def test_the_edges_0_and_120_pass(self, wa):
        self.assertEqual(self.post(patient_age=0).status_code, 201)
        Booking.objects.all().delete()
        self.assertEqual(self.post(patient_age=120).status_code, 201)


@mock.patch('bookings.views._whatsapp_async')
class WalkInAgeTests(TestCase):
    def setUp(self):
        cache.clear()
        self.hospital = Hospital.objects.create(name='H', city='Hindupur', mobile='9000000941',
                                                password='x', status='active')
        self.doctor = Doctor.objects.create(hospital=self.hospital, name='Anita', mobile='9000000942',
                                            fee=100, slots=[])
        self.desk = User.objects.create(username='desk', mobile='9000000943', role='hospital',
                                        last_name=str(self.hospital.id))
        self.client = APIClient()
        self.client.force_authenticate(self.desk)

    def walk_in(self, **extra):
        return self.client.post('/api/bookings/walk-in/', {
            'doctor_id': self.doctor.id, 'name': 'Ravi Kumar', 'mobile': '9876500022', **extra}, format='json')

    def test_age_is_saved_shown_in_the_queue_and_optional(self, wa):
        self.assertEqual(self.walk_in(patient_age=61).status_code, 201)
        self.assertEqual(Booking.objects.get().patient_age, 61)
        q = self.client.get(f'/api/bookings/queue/{self.hospital.id}/').data
        self.assertEqual([b['patient_age'] for b in q['waiting']], [61])
        Booking.objects.all().delete()
        self.assertEqual(self.walk_in().status_code, 201)
        self.assertIsNone(Booking.objects.get().patient_age)

    def test_a_bad_age_is_refused(self, wa):
        self.assertEqual(self.walk_in(patient_age=200).status_code, 400)
        self.assertFalse(Booking.objects.exists())


# ── the hospital's own day number, 1 to 500 ──────────────────────────────────
@override_settings(SELF_CHECKIN='on')
@mock.patch('django.utils.timezone.now', lambda: TEN_AM)
@mock.patch('bookings.views._whatsapp_async')
class DayNumberTests(TestCase):
    def setUp(self):
        cache.clear()
        self.hospital = Hospital.objects.create(
            name='Pinned', city='Hindupur', mobile='9000000961', password='x', status='active',
            latitude=PIN[0], longitude=PIN[1])
        self.a = Doctor.objects.create(hospital=self.hospital, name='A', mobile='9000000962', fee=1,
                                       max_per_slot=9, slots=[])
        self.b = Doctor.objects.create(hospital=self.hospital, name='B', mobile='9000000963', fee=1,
                                       max_per_slot=9, slots=[])
        self.desk = User.objects.create(username='desk', mobile='9000000964', role='hospital',
                                        last_name=str(self.hospital.id))
        self.client = APIClient()
        self.client.force_authenticate(self.desk)

    def walk_in(self, doctor, n):
        r = self.client.post('/api/bookings/walk-in/', {'doctor_id': doctor.id, 'name': 'Ravi Kumar',
                                                         'mobile': f'98765000{n:02d}'}, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        return r.data

    def test_walk_ins_count_up_per_doctor_from_1(self, wa):
        self.assertEqual([self.walk_in(self.a, n)['day_number'] for n in (1, 2, 3)], [1, 2, 3])
        self.assertEqual(self.walk_in(self.b, 4)['day_number'], 1)       # another doctor starts at 1

    def test_self_check_in_shares_the_same_count(self, wa):
        self.walk_in(self.a, 1)
        patient = APIClient()
        patient.force_authenticate(User.objects.create(username='p', mobile='9876500050', role='patient'))
        r = patient.post(POST, {'doctor_id': self.a.id, 'lat': PIN[0], 'lng': PIN[1]}, format='json')
        self.assertEqual((r.status_code, r.data['booking']['day_number']), (201, 2))

    def test_a_cancelled_number_is_not_handed_out_again(self, wa):
        self.walk_in(self.a, 1)
        Booking.objects.filter(day_number=1).update(status=Booking.CANCELLED)
        self.assertEqual(self.walk_in(self.a, 2)['day_number'], 2)

    def test_it_restarts_each_day(self, wa):
        from bookings.utils import next_day_number
        self.walk_in(self.a, 1)
        self.assertEqual(next_day_number(self.a, TODAY), 2)
        self.assertEqual(next_day_number(self.a, TODAY + timedelta(days=1)), 1)

    def test_it_stops_at_500(self, wa):
        from bookings.utils import next_day_number
        user = User.objects.create(username='x', mobile='9876500051', role='patient')
        Booking.objects.create(user=user, doctor=self.a, hospital=self.hospital, date=TODAY, slot='Walk-in',
                               token='TW-1-AAAAAA', status=Booking.CONFIRMED, day_number=499)
        self.assertEqual(next_day_number(self.a, TODAY), 500)
        Booking.objects.update(day_number=500)
        self.assertIsNone(next_day_number(self.a, TODAY))

    def test_an_online_booking_has_none(self, wa):
        user = User.objects.create(username='o', mobile='9876500052', role='patient')
        b = Booking.objects.create(user=user, doctor=self.a, hospital=self.hospital, date=TODAY,
                                   slot='Walk-in', token='TW-2-BBBBBB', status=Booking.CONFIRMED)
        self.assertIsNone(b.day_number)

    def test_the_tv_shows_the_day_number_and_online_tokens_keep_their_tw_ending(self, wa):
        from bookings.utils import tv_number
        self.assertEqual(tv_number('TW-143205-A1B2C3', 12), '12')
        self.assertEqual(tv_number('TW-143205-A1B2C3', None), 'A1B2C3')
        self.walk_in(self.a, 1)
        self.hospital.refresh_from_db()
        key = 'k' * 20
        Hospital.objects.filter(pk=self.hospital.pk).update(tv_key=key)
        d = APIClient().get(f'/api/hospitals/tv/{key}/').data['doctors'][0]
        self.assertEqual(d['next'], ['1'])
