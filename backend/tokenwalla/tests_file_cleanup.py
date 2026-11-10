"""ROADMAP 68: replacing or deleting a doctor photo, doctor banner or scan photo
deletes the old file from storage (on commit); a rolled-back save keeps it, a
storage failure never fails the save, and a name another row still uses is kept.

Files land in the temporary test MEDIA_ROOT (CLAUDE.md trap 4b), never Cloudinary.
Run:  python manage.py test tokenwalla.tests_file_cleanup
"""
import io
from unittest import mock

from django.core.files.storage import FileSystemStorage, default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.test import TestCase
from PIL import Image

from doctors.models import Doctor
from hospitals.models import Hospital
from scans.models import Scan


def png(name):
    buf = io.BytesIO()
    Image.new('RGB', (4, 4), (10, 10, 200)).save(buf, format='PNG')
    return SimpleUploadedFile(name, buf.getvalue(), content_type='image/png')


class FileCleanupTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Photo Clinic', city='Hyd', mobile='9355800001', password='x', status='active',
            kind=Hospital.SCAN_CENTER)
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Photo', specialization='GP',
            mobile='9355800002', fee=100, slots=['09:00 AM'],
            image=png('a.png'), hospital_image=png('banner.png'))
        self.old_image = self.doctor.image.name
        self.old_banner = self.doctor.hospital_image.name

    def _commit(self):
        # TestCase wraps everything in a transaction, so on_commit callbacks only
        # run when asked to.
        return self.captureOnCommitCallbacks(execute=True)

    def test_replacing_a_photo_deletes_the_old_file_only(self):
        with self._commit():
            self.doctor.image = png('b.png')
            self.doctor.save()
        self.assertFalse(default_storage.exists(self.old_image))
        self.assertTrue(default_storage.exists(self.doctor.image.name))
        self.assertTrue(default_storage.exists(self.old_banner))   # untouched field

    def test_clearing_the_banner_deletes_it(self):
        with self._commit():
            self.doctor.hospital_image = None
            self.doctor.save()
        self.assertFalse(default_storage.exists(self.old_banner))

    def test_saving_without_changing_a_photo_deletes_nothing(self):
        with self._commit():
            self.doctor.fee = 150
            self.doctor.save()
        self.assertTrue(default_storage.exists(self.old_image))
        self.assertTrue(default_storage.exists(self.old_banner))

    def test_deleting_the_row_deletes_its_files(self):
        with self._commit():
            self.doctor.delete()
        self.assertFalse(default_storage.exists(self.old_image))
        self.assertFalse(default_storage.exists(self.old_banner))

    def test_a_failed_save_keeps_the_old_photo(self):
        with self._commit():
            try:
                with transaction.atomic():
                    self.doctor.image = png('c.png')
                    self.doctor.save()
                    raise RuntimeError('rolled back')
            except RuntimeError:
                pass
        self.assertTrue(default_storage.exists(self.old_image))

    def test_a_storage_failure_does_not_fail_the_save(self):
        with mock.patch.object(FileSystemStorage, 'delete', side_effect=OSError('cloud down')):
            with self._commit():
                self.doctor.image = png('d.png')
                self.doctor.save()          # must not raise
        self.doctor.refresh_from_db()
        self.assertNotEqual(self.doctor.image.name, self.old_image)

    def test_a_file_another_row_still_uses_is_kept(self):
        twin = Doctor.objects.create(
            hospital=self.hospital, name='Dr Twin', specialization='GP',
            mobile='9355800003', fee=100, slots=['09:00 AM'])
        Doctor.objects.filter(pk=twin.pk).update(image=self.old_image)   # shared name
        with self._commit():
            self.doctor.image = png('e.png')
            self.doctor.save()
        self.assertTrue(default_storage.exists(self.old_image))

    def test_scan_photo_replace_and_delete(self):
        scan = Scan.objects.create(
            center=self.hospital, name='CT Head', modality='CT', price=2500,
            max_per_slot=1, slots=['09:00 AM'], days=['Mon'], image=png('s1.png'))
        first = scan.image.name
        with self._commit():
            scan.image = png('s2.png')
            scan.save()
        self.assertFalse(default_storage.exists(first))
        second = scan.image.name
        with self._commit():
            scan.delete()
        self.assertFalse(default_storage.exists(second))
