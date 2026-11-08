"""
PR #226: the doctor API carries the hospital's number, read-only.

`hospital_mobile` is how the booking token gets a tap-to-call "Hospital
Contact" row. It is additive and adds no exposure: GET /api/hospitals/ is
public and already returns the same `mobile`. It must not be writable through
the doctor form, because that number is the hospital's login identity.

Run:  python manage.py test doctors.tests_hospital_mobile
"""
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from doctors.models import Doctor
from hospitals.models import Hospital

User = get_user_model()


class HospitalMobileTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(name='Call Clinic', city='Hyd', mobile='9355600001',
                                                password='x', status='active')
        self.doctor = Doctor.objects.create(hospital=self.hospital, name='Dr Call',
                                            specialization='GP', mobile='9355600002', fee=200,
                                            slots=['09:00 AM'])

    def test_the_public_doctor_page_carries_the_hospital_number(self):
        r = APIClient().get(f'/api/doctors/{self.doctor.id}/')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['hospital_mobile'], '9355600001')

    def test_it_was_already_public_on_the_hospital_list(self):
        r = APIClient().get('/api/hospitals/')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIn('9355600001', [h.get('mobile') for h in r.json()])

    def test_the_doctor_form_cannot_change_the_hospital_number(self):
        staff = User.objects.create(username='9355600001', mobile='9355600001',
                                    role='hospital', last_name=str(self.hospital.id))
        c = APIClient()
        c.force_authenticate(staff)
        c.patch(f'/api/doctors/{self.doctor.id}/', {'hospital_mobile': '9000000000'}, format='json')
        self.hospital.refresh_from_db()
        self.assertEqual(self.hospital.mobile, '9355600001')
