"""Front desk and admin can move a waiting patient, free (no fee, no waiver used)."""
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital

User = get_user_model()


class _Setup(TestCase):
    def setUp(self):
        self.day = timezone.localdate() + timedelta(days=2)
        self.hospital = Hospital.objects.create(
            name='Desk Clinic', city='Hindupur', mobile='9000001501',
            status='active', password='x')
        self.other = Hospital.objects.create(
            name='Other Clinic', city='Hindupur', mobile='9000001502',
            status='active', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Rao', specialization='GP',
            mobile='9000001503', fee=200, slots=['09:00 AM', '10:00 AM'],
            max_per_slot=5)
        self.patient = User.objects.create(
            username='pat', mobile='9000001504', role='patient')
        self.booking = Booking.objects.create(
            user=self.patient, doctor=self.doctor, hospital=self.hospital,
            date=self.day, slot='09:00 AM', token='TW-STAFF-1',
            status='CONFIRMED', free_reschedule=False)

    def as_user(self, **kw):
        u = User.objects.create(**kw)
        c = APIClient()
        c.force_authenticate(u)
        return c

    def move(self, client, slot='10:00 AM', booking=None):
        b = booking or self.booking
        return client.patch(f'/api/bookings/staff-reschedule/{b.id}/',
                            {'date': str(self.day), 'slot': slot}, format='json')

    def desk(self, hospital):
        return self.as_user(username=f'desk{hospital.id}', mobile=f'91000015{hospital.id:02d}',
                            role='hospital', last_name=str(hospital.id))


class StaffRescheduleTests(_Setup):
    def test_own_hospital_moves_it_for_free(self):
        r = self.move(self.desk(self.hospital))
        self.assertEqual(r.status_code, 200, r.content)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.slot, '10:00 AM')

    def test_patient_waiver_is_left_alone(self):
        Booking.objects.filter(pk=self.booking.pk).update(free_reschedule=True)
        self.assertEqual(self.move(self.desk(self.hospital)).status_code, 200)
        self.booking.refresh_from_db()
        self.assertTrue(self.booking.free_reschedule)

    def test_admin_can_move_any_hospital(self):
        admin = self.as_user(username='adm', mobile='9000001509', role='admin')
        self.assertEqual(self.move(admin).status_code, 200)

    def test_another_hospital_is_refused(self):
        r = self.move(self.desk(self.other))
        self.assertEqual(r.status_code, 403)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.slot, '09:00 AM')

    def test_patient_is_refused(self):
        c = APIClient()
        c.force_authenticate(self.patient)
        self.assertEqual(self.move(c).status_code, 403)

    def test_only_waiting_bookings_move(self):
        Booking.objects.filter(pk=self.booking.pk).update(status='COMPLETED')
        self.assertEqual(self.move(self.desk(self.hospital)).status_code, 400)

    def test_unknown_slot_and_full_slot_refused(self):
        desk = self.desk(self.hospital)
        self.assertEqual(self.move(desk, slot='11:00 PM').status_code, 400)
        Doctor.objects.filter(pk=self.doctor.pk).update(max_per_slot=1)
        Booking.objects.create(
            user=self.patient, doctor=self.doctor, hospital=self.hospital,
            date=self.day, slot='10:00 AM', token='TW-STAFF-2', status='CONFIRMED')
        self.assertEqual(self.move(desk).status_code, 400)


class StaffRescheduleGapsTests(_Setup):
    """Working days, who moved it, and telling the patient."""

    def test_closed_day_refused(self):
        closed = self.day.strftime('%a')
        Doctor.objects.filter(pk=self.doctor.pk).update(
            days=[d for d in ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'] if d != closed])
        r = self.move(self.desk(self.hospital))
        self.assertEqual(r.status_code, 400)
        self.assertIn('Closed', r.json()['message'])

    def test_no_days_set_means_no_rule(self):
        Doctor.objects.filter(pk=self.doctor.pk).update(days=[])
        self.assertEqual(self.move(self.desk(self.hospital)).status_code, 200)

    def test_records_who_moved_it(self):
        self.move(self.desk(self.hospital))
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.moved_by, 'hospital')
        self.assertIsNotNone(self.booking.moved_at)
        admin = self.as_user(username='adm2', mobile='9000001510', role='admin')
        r = self.move(admin, slot='09:00 AM')
        self.assertEqual(r.json()['booking']['moved_by'], 'admin')

    def test_patient_is_told_after_commit(self):
        with mock.patch('bookings.views._whatsapp_async') as wa, \
                self.captureOnCommitCallbacks(execute=True):
            self.move(self.desk(self.hospital))
        wa.assert_called_once()
        self.assertEqual(wa.call_args[0][1].pk, self.booking.pk)

    def test_refused_move_tells_nobody(self):
        with mock.patch('bookings.views._whatsapp_async') as wa, \
                self.captureOnCommitCallbacks(execute=True):
            self.move(self.desk(self.hospital), slot='11:00 PM')
        wa.assert_not_called()

    def test_notice_sends_push_and_confirmation(self):
        from bookings.views import _notify_moved
        with mock.patch('bookings.views.push_booking_moved') as push, \
                mock.patch('bookings.views.send_booking_confirmation') as wa:
            _notify_moved(self.booking)
        push.assert_called_once_with(self.booking)
        wa.assert_called_once_with(self.booking)

    def test_patient_free_reschedule_not_marked_moved(self):
        Booking.objects.filter(pk=self.booking.pk).update(free_reschedule=True)
        c = APIClient(); c.force_authenticate(self.patient)
        self.assertEqual(c.patch(f'/api/bookings/reschedule/{self.booking.id}/',
                                 {'date': str(self.day), 'slot': '10:00 AM'}, format='json').status_code, 200)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.moved_by, '')
