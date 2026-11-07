"""
ROADMAP 65b, fix 4: hospital gallery photos, banner and logo are checked.

HospitalPhotoView created the row straight from the upload and
HospitalDetailView assigned request.FILES directly, so neither ran image
validation (a model save doesn't) and neither had a size limit. Each upload is
now decoded by Pillow — the same check doctor images get through DRF's
ImageField — and capped at 10 MB, before anything is assigned or deleted.

Uploads land in the temporary test MEDIA_ROOT (CLAUDE.md trap 4b).

Run:  python manage.py test hospitals.tests_image_uploads
"""
import io

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from PIL import Image
from rest_framework.test import APIClient

from hospitals.models import Hospital, HospitalPhoto

User = get_user_model()


def png(name='photo.png', size=(8, 8)):
    buf = io.BytesIO()
    Image.new('RGB', size, (200, 30, 30)).save(buf, format='PNG')
    return SimpleUploadedFile(name, buf.getvalue(), content_type='image/png')


def not_an_image(name='photo.jpg'):
    return SimpleUploadedFile(name, b'this is plain text, not a picture', content_type='image/jpeg')


class HospitalImageUploadTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Upload Clinic', city='Hyd', mobile='9355700001', password='x', status='active')
        self.staff = User.objects.create(username='9355700001', mobile='9355700001',
                                         role='hospital', last_name=str(self.hospital.id))
        self.client = APIClient()
        self.client.force_authenticate(self.staff)

    def _photo(self, upload):
        return self.client.post(f'/api/hospitals/{self.hospital.id}/photos/',
                                {'image': upload}, format='multipart')

    def test_a_text_file_named_jpg_is_refused_from_the_gallery(self):
        r = self._photo(not_an_image())
        self.assertEqual(r.status_code, 400, r.content)
        self.assertFalse(HospitalPhoto.objects.exists())

    def test_an_11_mb_upload_is_refused(self):
        big = SimpleUploadedFile('huge.png', b'\0' * (11 * 1024 * 1024), content_type='image/png')
        r = self._photo(big)
        self.assertEqual(r.status_code, 400, r.content)
        self.assertIn('10 MB', r.json()['message'])
        self.assertFalse(HospitalPhoto.objects.exists())

    def test_a_real_png_is_accepted(self):
        r = self._photo(png())
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(HospitalPhoto.objects.count(), 1)

    def _patch(self, **files):
        return self.client.patch(f'/api/hospitals/{self.hospital.id}/', files, format='multipart')

    def test_a_refused_logo_leaves_the_old_logo_in_place(self):
        self.assertEqual(self._patch(logo=png('logo.png')).status_code, 200)
        self.hospital.refresh_from_db()
        old = self.hospital.logo.name
        self.assertTrue(old)

        r = self._patch(logo=not_an_image('logo.jpg'))
        self.assertEqual(r.status_code, 400, r.content)
        self.hospital.refresh_from_db()
        self.assertEqual(self.hospital.logo.name, old)
        self.assertTrue(self.hospital.logo.storage.exists(old))

    def test_a_refused_banner_is_a_400(self):
        r = self._patch(image=not_an_image('banner.jpg'))
        self.assertEqual(r.status_code, 400, r.content)
        self.hospital.refresh_from_db()
        self.assertFalse(self.hospital.image)
