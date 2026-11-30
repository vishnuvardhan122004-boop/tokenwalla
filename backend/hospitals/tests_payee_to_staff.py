"""Migration 0023 copies each hospital's saved front-desk payee into Staff (ROADMAP 92).

The front-desk person's boxes are gone from the website and the app, and with
STAFF_NAMED_ONLY on only a named staff member is paid, so a saved front-desk
person must become a staff row: same name, UPI and phone, a hashed random PIN,
nothing else changed, and safe to run twice.
"""
import importlib

from django.apps import apps
from django.contrib.auth.hashers import identify_hasher
from django.test import TestCase
from django.utils import timezone

from hospitals.models import Hospital, HospitalStaff

copy_payees = importlib.import_module('hospitals.migrations.0023_front_desk_payee_to_staff').copy_payees


class FrontDeskPayeeToStaffTests(TestCase):
    _n = 0

    def hospital(self, **payee):
        FrontDeskPayeeToStaffTests._n += 1
        return Hospital.objects.create(name=f'Clinic {self._n}', city='Hindupur', status='active',
                                       mobile=f'90000{self._n:05d}', password='x', **payee)

    def run_it(self):
        copy_payees(apps, None)

    def staff(self, h):
        return list(HospitalStaff.objects.filter(hospital=h))

    def test_a_saved_payee_becomes_a_staff_member_with_the_same_details(self):
        when = timezone.now()
        h = self.hospital(incentive_name='Ravi', incentive_upi='ravi@okhdfc', incentive_phone='+91 98765 43210',
                          incentive_upi_changed_at=when)
        self.run_it()
        [s] = self.staff(h)
        self.assertEqual((s.name, s.upi, s.phone, s.active, s.deleted_at), ('Ravi', 'ravi@okhdfc', '9876543210', True, None))
        self.assertEqual(s.upi_changed_at, when)

    def test_the_pin_is_stored_hashed_never_blank_or_plain(self):
        a = self.hospital(incentive_name='Ravi', incentive_upi='ravi@okhdfc')
        b = self.hospital(incentive_name='Lata', incentive_upi='lata@oksbi')
        self.run_it()
        [ra], [la] = self.staff(a), self.staff(b)
        for s in (ra, la):
            self.assertNotRegex(s.pin_hash, r'^\d{4}$')
            identify_hasher(s.pin_hash)          # raises if it is not a Django password hash
        self.assertNotEqual(ra.pin_hash, la.pin_hash)

    def test_the_hospital_payee_itself_is_left_alone(self):
        h = self.hospital(incentive_name='Ravi', incentive_upi='ravi@okhdfc', incentive_phone='9876543210',
                          incentive_frequency='WEEKLY')
        self.run_it()
        h.refresh_from_db()
        self.assertEqual((h.incentive_name, h.incentive_upi, h.incentive_phone, h.incentive_frequency),
                         ('Ravi', 'ravi@okhdfc', '9876543210', 'WEEKLY'))

    def test_no_upi_means_nobody_to_copy(self):
        h = self.hospital(incentive_name='Ravi', incentive_upi='   ', incentive_phone='9876543210')
        g = self.hospital()
        self.run_it()
        self.assertEqual(self.staff(h) + self.staff(g), [])

    def test_no_name_is_called_front_desk(self):
        h = self.hospital(incentive_upi='desk@okicici')
        self.run_it()
        self.assertEqual(self.staff(h)[0].name, 'Front desk')

    def test_a_bad_phone_is_left_blank(self):
        h = self.hospital(incentive_name='Ravi', incentive_upi='ravi@okhdfc', incentive_phone='12345')
        self.run_it()
        self.assertEqual(self.staff(h)[0].phone, '')

    def test_someone_already_on_the_list_with_that_upi_is_not_added_twice(self):
        h = self.hospital(incentive_name='Ravi', incentive_upi='Ravi@OKHDFC')
        HospitalStaff.objects.create(hospital=h, name='Ravi K', upi='ravi@okhdfc', phone='9111111111', pin_hash='x')
        self.run_it()
        self.assertEqual([s.name for s in self.staff(h)], ['Ravi K'])

    def test_a_deleted_person_on_that_upi_does_not_stop_the_copy(self):
        h = self.hospital(incentive_name='Ravi', incentive_upi='ravi@okhdfc')
        HospitalStaff.objects.create(hospital=h, name='Old Ravi', upi='ravi@okhdfc', pin_hash='x',
                                     active=False, deleted_at=timezone.now())
        self.run_it()
        self.assertEqual(sorted(s.name for s in self.staff(h)), ['Old Ravi', 'Ravi'])

    def test_a_phone_another_staff_member_uses_is_left_blank(self):
        h = self.hospital(incentive_name='Ravi', incentive_upi='ravi@okhdfc', incentive_phone='9111111111')
        HospitalStaff.objects.create(hospital=h, name='Sita', upi='sita@okaxis', phone='9111111111', pin_hash='x')
        self.run_it()
        ravi = HospitalStaff.objects.get(hospital=h, name='Ravi')
        self.assertEqual(ravi.phone, '')

    def test_running_twice_adds_nobody_new(self):
        h = self.hospital(incentive_name='Ravi', incentive_upi='ravi@okhdfc', incentive_phone='9876543210')
        self.run_it()
        self.run_it()
        self.assertEqual(len(self.staff(h)), 1)

    def test_each_hospital_gets_only_its_own_person(self):
        a = self.hospital(incentive_name='Ravi', incentive_upi='ravi@okhdfc')
        b = self.hospital(incentive_name='Lata', incentive_upi='lata@oksbi')
        self.run_it()
        self.assertEqual([s.name for s in self.staff(a)], ['Ravi'])
        self.assertEqual([s.name for s in self.staff(b)], ['Lata'])
