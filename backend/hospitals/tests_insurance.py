"""
ROADMAP 109: which insurance does this hospital take?

The hospital ticks codes from a fixed list (plus one "Other" box) on its Profile
through the existing PATCH /api/hospitals/<id>/. Patients read it back on the
hospital and, as `hospital_insurance_*`, on every doctor. Nothing here touches
a booking or a payment.

Run:  python manage.py test hospitals.tests_insurance
"""
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from doctors.models import Doctor
from hospitals.models import INSURANCE_CODES, Hospital

User = get_user_model()


def _hospital(mobile, **kw):
    h = Hospital.objects.create(name=f'Ins {mobile}', city='Hyd', mobile=mobile,
                                password='x', status='active', **kw)
    u = User.objects.create(username=mobile, mobile=mobile, role='hospital', last_name=str(h.id))
    return h, u


def _client(user=None):
    c = APIClient()
    if user:
        c.force_authenticate(user)
    return c


class InsuranceWriteTests(TestCase):
    def setUp(self):
        self.h, self.owner = _hospital('9355910001')

    def _patch(self, user, **data):
        return _client(user).patch(f'/api/hospitals/{self.h.id}/', data, format='json')

    def test_default_is_empty(self):
        h = Hospital.objects.create(name='Fresh', city='Hyd', mobile='9355910009', password='x')
        self.assertEqual(h.insurance_schemes, [])
        self.assertEqual(h.insurance_other, '')
        body = _client().get(f'/api/hospitals/{self.h.id}/').json()
        self.assertEqual(body['insurance_schemes'], [])
        self.assertEqual(body['insurance_other'], '')

    def test_the_hospital_saves_its_list_and_other_is_trimmed(self):
        r = self._patch(self.owner, insurance_schemes=['AAROGYASRI', 'PMJAY'],
                        insurance_other='  Jeevan Arogya  ')
        self.assertEqual(r.status_code, 200, r.content)
        self.h.refresh_from_db()
        self.assertEqual(self.h.insurance_schemes, ['AAROGYASRI', 'PMJAY'])
        self.assertEqual(self.h.insurance_other, 'Jeevan Arogya')
        self.assertEqual(r.json()['insurance_schemes'], ['AAROGYASRI', 'PMJAY'])

    def test_every_listed_code_is_accepted_and_ticking_nothing_clears(self):
        self.assertEqual(len(INSURANCE_CODES), 6)
        self.assertIn('CMCHIS', INSURANCE_CODES)
        self.assertEqual(self._patch(self.owner, insurance_schemes=INSURANCE_CODES).status_code, 200)
        self.assertEqual(self._patch(self.owner, insurance_schemes=[]).status_code, 200)
        self.h.refresh_from_db()
        self.assertEqual(self.h.insurance_schemes, [])

    def test_cmchis_is_accepted(self):
        r = self._patch(self.owner, insurance_schemes=['CMCHIS'])
        self.assertEqual(r.status_code, 200, r.content)
        self.h.refresh_from_db()
        self.assertEqual(self.h.insurance_schemes, ['CMCHIS'])

    def test_an_unknown_code_is_refused_in_plain_words_and_nothing_is_saved(self):
        r = self._patch(self.owner, insurance_schemes=['PMJAY', 'MADE_UP'], city='Changed')
        self.assertEqual(r.status_code, 400)
        self.assertIn('not on our list', r.json()['message'])
        self.h.refresh_from_db()
        self.assertEqual(self.h.insurance_schemes, [])
        self.assertEqual(self.h.city, 'Hyd')

    def test_a_repeated_code_and_a_non_list_are_refused(self):
        self.assertEqual(self._patch(self.owner, insurance_schemes=['PMJAY', 'PMJAY']).status_code, 400)
        self.assertEqual(self._patch(self.owner, insurance_schemes='PMJAY').status_code, 400)
        self.assertEqual(self._patch(self.owner, insurance_schemes=[{'a': 1}]).status_code, 400)

    def test_other_over_200_letters_is_refused(self):
        self.assertEqual(self._patch(self.owner, insurance_other='x' * 201).status_code, 400)
        self.assertEqual(self._patch(self.owner, insurance_other='x' * 200).status_code, 200)

    def test_an_admin_can_edit_it(self):
        admin = User.objects.create(username='9355910099', mobile='9355910099', role='admin', is_staff=True)
        r = self._patch(admin, insurance_schemes=['PMJAY'])
        self.assertEqual(r.status_code, 200, r.content)
        self.h.refresh_from_db()
        self.assertEqual(self.h.insurance_schemes, ['PMJAY'])

    def test_another_hospital_a_patient_and_a_stranger_cannot_write_it(self):
        _, other_owner = _hospital('9355910002')
        patient = User.objects.create(username='9355910003', mobile='9355910003', role='patient')
        for who in (other_owner, patient):
            with self.subTest(who=who.role):
                self.assertEqual(self._patch(who, insurance_schemes=['PMJAY']).status_code, 403)
        self.assertEqual(self._patch(None, insurance_schemes=['PMJAY']).status_code, 401)
        self.h.refresh_from_db()
        self.assertEqual(self.h.insurance_schemes, [])


class InsuranceReadTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.h, _ = _hospital('9355910011', insurance_schemes=['AAROGYASRI', 'ESI'],
                              insurance_other='Local TPA')
        self.plain, _ = _hospital('9355910012')

    def _doctor(self, h, n):
        return Doctor.objects.create(hospital=h, name=f'Dr I{n}', specialization='GP',
                                     mobile=f'93559200{n:02d}', fee=200, slots=['09:00 AM'])

    def test_doctor_list_and_detail_carry_the_hospitals_insurance(self):
        d = self._doctor(self.h, 1)
        p = self._doctor(self.plain, 2)
        rows = {x['id']: x for x in _client().get('/api/doctors/').json()}
        self.assertEqual(rows[d.id]['hospital_insurance_schemes'], ['AAROGYASRI', 'ESI'])
        self.assertEqual(rows[d.id]['hospital_insurance_other'], 'Local TPA')
        self.assertEqual(rows[p.id]['hospital_insurance_schemes'], [])
        self.assertEqual(rows[p.id]['hospital_insurance_other'], '')
        one = _client().get(f'/api/doctors/{d.id}/').json()
        self.assertEqual(one['hospital_insurance_schemes'], ['AAROGYASRI', 'ESI'])

    def test_the_hospital_list_carries_it_too(self):
        self._doctor(self.h, 1)  # a hospital with no doctor is left out of the list
        rows = {x['id']: x for x in _client().get('/api/hospitals/').json()}
        self.assertEqual(rows[self.h.id]['insurance_schemes'], ['AAROGYASRI', 'ESI'])

    def test_doctor_list_query_count_does_not_grow(self):
        def count():
            cache.clear()
            with CaptureQueriesContext(connection) as q:
                self.assertEqual(_client().get('/api/doctors/').status_code, 200)
            return len(q)
        for n in range(2):
            self._doctor(self.h, n)
        small = count()
        for n in range(2, 8):
            self._doctor(self.h, n)
        self.assertEqual(small, count())
