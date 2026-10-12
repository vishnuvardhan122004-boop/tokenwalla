"""Doctor.whatsapp_number — the booking-alert number, and who is allowed to read it.

The whole point of this field is that it is NOT `mobile`: `mobile` is the
clinic's public call-us number, this is the doctor's own handset. DoctorSerializer
feeds the anonymous doctor list and detail pages, so the number has to be
stripped for everyone except the hospital that typed it in. A regression here
publishes a doctor's personal phone number on a public endpoint, which no test
of the happy path would notice.
"""
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from doctors.models import Doctor
from hospitals.models import Hospital

User = get_user_model()


class WhatsAppNumberVisibilityTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.hospital = Hospital.objects.create(
            name='City Care', city='Hindupur', mobile='9000000601', password='x')
        self.other_hospital = Hospital.objects.create(
            name='Rainbow', city='Hindupur', mobile='9000000602', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Anita Rao', specialization='GP',
            mobile='9000000603', fee=200, slots=['09:00 AM'],
            whatsapp_number='9000000609',
        )
        self.staff = User.objects.create(
            username='9000000601', mobile='9000000601', role='hospital',
            last_name=str(self.hospital.id))
        self.other_staff = User.objects.create(
            username='9000000602', mobile='9000000602', role='hospital',
            last_name=str(self.other_hospital.id))
        self.admin = User.objects.create(
            username='admin', mobile='9000000600', role='admin')
        self.patient = User.objects.create(
            username='9000000604', mobile='9000000604', role='patient')

    def url(self):
        return f'/api/doctors/{self.doctor.id}/'

    def test_anonymous_detail_does_not_expose_the_number(self):
        r = self.client.get(self.url())
        self.assertEqual(r.status_code, 200)
        self.assertNotIn('whatsapp_number', r.data)
        # The public call-us number is still there — this is a targeted strip.
        self.assertEqual(r.data['mobile'], '9000000603')

    def test_anonymous_list_does_not_expose_the_number(self):
        r = self.client.get('/api/doctors/')
        self.assertEqual(r.status_code, 200)
        rows = r.data['results'] if isinstance(r.data, dict) else r.data
        self.assertTrue(rows)
        for row in rows:
            self.assertNotIn('whatsapp_number', row)

    def test_a_patient_does_not_see_the_number(self):
        self.client.force_authenticate(self.patient)
        r = self.client.get(self.url())
        self.assertNotIn('whatsapp_number', r.data)

    def test_another_hospitals_staff_does_not_see_the_number(self):
        self.client.force_authenticate(self.other_staff)
        r = self.client.get(self.url())
        self.assertNotIn('whatsapp_number', r.data)

    def test_the_owning_hospital_reads_it_back_to_edit_the_form(self):
        self.client.force_authenticate(self.staff)
        r = self.client.get(self.url())
        self.assertEqual(r.data['whatsapp_number'], '9000000609')

    def test_an_admin_sees_it(self):
        self.client.force_authenticate(self.admin)
        r = self.client.get(self.url())
        self.assertEqual(r.data['whatsapp_number'], '9000000609')


class WhatsAppNumberWriteTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.hospital = Hospital.objects.create(
            name='City Care', city='Hindupur', mobile='9000000611', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Anita Rao', specialization='GP',
            mobile='9000000613', fee=200, slots=['09:00 AM'])
        self.staff = User.objects.create(
            username='9000000611', mobile='9000000611', role='hospital',
            last_name=str(self.hospital.id))
        self.client.force_authenticate(self.staff)

    def url(self):
        return f'/api/doctors/{self.doctor.id}/'

    def test_the_hospital_can_set_it(self):
        r = self.client.patch(self.url(), {'whatsapp_number': '9000000619'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.whatsapp_number, '9000000619')

    def test_a_junk_number_is_refused_keyed_on_the_field(self):
        """A typo here is silent in production — the doctor simply never hears
        about a booking — so it has to fail at the form, not at send time."""
        r = self.client.patch(self.url(), {'whatsapp_number': '12345'}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('whatsapp_number', r.data.get('errors', r.data))

    def test_clearing_it_back_to_blank_is_allowed(self):
        self.doctor.whatsapp_number = '9000000619'
        self.doctor.save(update_fields=['whatsapp_number'])

        r = self.client.patch(self.url(), {'whatsapp_number': ''}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.whatsapp_number, '')

    def test_it_is_not_required_to_save_a_doctor(self):
        """Every existing doctor has a blank one; editing an unrelated field
        must not start demanding it."""
        r = self.client.patch(self.url(), {'fee': 300}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
