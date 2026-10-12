"""
Scan reports — who may upload, who may read, and who may not.

A scan report is medical PII. The access rules are the feature; the upload is
almost incidental. So most of this file is negative assertions, and the one that
matters most is that the storage URL never appears in any response — a URL is a
bearer token, and a WhatsApp message is forwardable.

Every test that reaches the upload endpoint patches
`scans.views._notify_report_ready_async`. That thread writes a WhatsAppLog row
and outlives the test; unpatched it collides with a later, unrelated test's
first write against the shared-cache SQLite. See CLAUDE.md.
"""
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from notifications.models import WhatsAppLog
from notifications.whatsapp import send_scan_report_ready
from scans.models import Scan, ScanReport

User = get_user_model()


def a_pdf(name='report.pdf'):
    return SimpleUploadedFile(name, b'%PDF-1.4 fake report', content_type='application/pdf')


@mock.patch('scans.views._notify_report_ready_async', lambda r: None)
class ScanReportAccessTests(TestCase):
    def setUp(self):
        self.patient = User.objects.create(
            username='patient', mobile='9000000801', first_name='Rahul')
        self.other_patient = User.objects.create(
            username='other', mobile='9000000802', first_name='Someone Else')

        self.centre = Hospital.objects.create(
            name='Vijaya Diagnostics', city='Hindupur', mobile='9000000803',
            status='active', password='x', kind=Hospital.SCAN_CENTER)
        self.other_centre = Hospital.objects.create(
            name='Lucid Diagnostics', city='Hindupur', mobile='9000000804',
            status='active', password='x', kind=Hospital.SCAN_CENTER)

        self.scan = Scan.objects.create(
            center=self.centre, name='MRI Brain', price=4500, slots=['09:00 AM'])
        self.booking = Booking.objects.create(
            user=self.patient, scan=self.scan, hospital=self.centre,
            date=timezone.localdate() - timedelta(days=1), slot='09:00 AM',
            token='TW-RPT-1', status=Booking.COMPLETED)

        self.url = f'/api/bookings/{self.booking.id}/reports/'

    def client_for(self, user):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f'Bearer {RefreshToken.for_user(user).access_token}')
        return c

    def centre_client(self, centre):
        staff = User.objects.create(
            username=f'centre-{centre.id}', mobile=f'90000009{centre.id:02d}',
            role='hospital', last_name=str(centre.id))
        return self.client_for(staff)

    def doctor_booking(self):
        hospital = Hospital.objects.create(
            name='Sri Sarwodhaya', city='Hindupur', mobile='9000000805',
            status='active', password='x')
        doctor = Doctor.objects.create(
            hospital=hospital, name='Dr Rao', specialization='GP',
            mobile='9000000806', fee=200, slots=['09:00 AM'])
        return Booking.objects.create(
            user=self.patient, doctor=doctor, hospital=hospital,
            date=timezone.localdate(), slot='09:00 AM', token='TW-DOC-1')

    def upload(self, client=None):
        return (client or self.centre_client(self.centre)).post(
            self.url, {'file': a_pdf(), 'title': 'MRI Brain report'}, format='multipart')

    # ── upload ───────────────────────────────────────────────────────────────
    def test_the_centre_can_upload(self):
        r = self.upload()
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(ScanReport.objects.count(), 1)

    def test_a_patient_cannot_upload_their_own_report(self):
        """Reading your report and publishing one are different powers."""
        r = self.upload(self.client_for(self.patient))
        self.assertEqual(r.status_code, 404)
        self.assertEqual(ScanReport.objects.count(), 0)

    def test_another_centre_cannot_upload(self):
        r = self.upload(self.centre_client(self.other_centre))
        self.assertEqual(r.status_code, 404)
        self.assertEqual(ScanReport.objects.count(), 0)

    def test_anonymous_cannot_upload(self):
        r = APIClient().post(self.url, {'file': a_pdf()}, format='multipart')
        self.assertIn(r.status_code, (401, 403))

    def test_a_hospital_can_share_against_a_doctor_booking(self):
        """A discharge summary is the same object as a scan PDF. The old
        scan-only gate meant nothing but "we shipped centres first"."""
        b = self.doctor_booking()
        r = self.centre_client(b.hospital).post(
            f'/api/bookings/{b.id}/reports/', {'file': a_pdf()}, format='multipart')
        self.assertEqual(r.status_code, 201, r.content)

    def test_a_file_is_required(self):
        r = self.centre_client(self.centre).post(self.url, {'title': 'x'}, format='multipart')
        self.assertEqual(r.status_code, 400)

    def test_an_executable_file_type_is_refused(self):
        """The file is stored under our domain and opened in a WebView. An
        allow-list, because .html and .svg run scripts."""
        bad = SimpleUploadedFile('x.html', b'<script>alert(1)</script>',
                                 content_type='text/html')
        r = self.centre_client(self.centre).post(
            self.url, {'file': bad}, format='multipart')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(ScanReport.objects.count(), 0)

    def test_an_oversized_file_is_refused(self):
        big = SimpleUploadedFile('huge.pdf', b'x' * (16 * 1024 * 1024),
                                 content_type='application/pdf')
        r = self.centre_client(self.centre).post(
            self.url, {'file': big}, format='multipart')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(ScanReport.objects.count(), 0)

    # ── delete ───────────────────────────────────────────────────────────────
    def detail_url(self):
        return f'{self.url}{ScanReport.objects.first().id}/'

    def test_the_centre_can_delete_its_own_upload(self):
        staff = self.centre_client(self.centre)   # one staff account, two calls
        self.upload(staff)
        r = staff.delete(self.detail_url())
        self.assertEqual(r.status_code, 204)
        self.assertEqual(ScanReport.objects.count(), 0)

    def test_the_patient_cannot_delete_a_report(self):
        self.upload()
        r = self.client_for(self.patient).delete(self.detail_url())
        self.assertEqual(r.status_code, 404)
        self.assertEqual(ScanReport.objects.count(), 1)

    # ── my documents ─────────────────────────────────────────────────────────
    def test_my_documents_lists_across_bookings_and_only_mine(self):
        self.upload()
        b = self.doctor_booking()
        self.centre_client(b.hospital).post(
            f'/api/bookings/{b.id}/reports/', {'file': a_pdf()}, format='multipart')

        rows = self.client_for(self.patient).get('/api/bookings/reports/mine/').json()
        self.assertEqual(len(rows), 2)
        self.assertNotIn('file', rows[0])           # the storage URL, never
        self.assertTrue(rows[0]['hospital_name'])   # named, or the list is six "Report"s
        # The extension the client names the saved file from. Storage does not
        # keep it, so if this is ever dropped a JPEG saves as .pdf and opens in
        # nothing.
        self.assertTrue(rows[0]['original_name'].endswith('.pdf'))

        self.assertEqual(
            self.client_for(self.other_patient).get('/api/bookings/reports/mine/').json(), [])

    # ── read ─────────────────────────────────────────────────────────────────
    def test_the_patient_can_list_their_reports(self):
        self.upload()
        r = self.client_for(self.patient).get(self.url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.json()), 1)

    def test_another_patient_cannot_list_them(self):
        self.upload()
        r = self.client_for(self.other_patient).get(self.url)
        self.assertEqual(r.status_code, 404)

    def test_another_centre_cannot_list_them(self):
        self.upload()
        r = self.centre_client(self.other_centre).get(self.url)
        self.assertEqual(r.status_code, 404)

    def test_the_response_never_exposes_the_storage_url(self):
        """The whole privacy model in one assertion. A storage URL is a bearer
        token — anyone holding it reads the report forever, with no login."""
        self.upload()
        body = self.client_for(self.patient).get(self.url).json()
        blob = str(body)
        self.assertNotIn('scan_reports/', blob)
        self.assertNotIn('.pdf', body[0]['download_url'])
        self.assertNotIn('file', body[0])
        self.assertTrue(body[0]['download_url'].endswith('/download/'))

    # ── download ─────────────────────────────────────────────────────────────
    def test_the_patient_can_download(self):
        rid = self.upload().json()['id']
        r = self.client_for(self.patient).get(f'{self.url}{rid}/download/')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'%PDF', b''.join(r.streaming_content))

    def test_another_patient_cannot_download(self):
        rid = self.upload().json()['id']
        r = self.client_for(self.other_patient).get(f'{self.url}{rid}/download/')
        self.assertEqual(r.status_code, 404)

    def test_anonymous_cannot_download(self):
        rid = self.upload().json()['id']
        r = APIClient().get(f'{self.url}{rid}/download/')
        self.assertIn(r.status_code, (401, 403))

    def test_a_report_cannot_be_fetched_through_someone_elses_booking(self):
        """The report id alone must never be enough — access is decided by the
        BOOKING, which is why the route is nested under it."""
        rid = self.upload().json()['id']
        victim_booking = Booking.objects.create(
            user=self.other_patient, scan=self.scan, hospital=self.centre,
            date=timezone.localdate(), slot='09:00 AM', token='TW-RPT-2')
        r = self.client_for(self.other_patient).get(
            f'/api/bookings/{victim_booking.id}/reports/{rid}/download/')
        self.assertEqual(r.status_code, 404)


class ScanReportNotifyTests(TestCase):
    """The notification is fire-and-forget and must never fail the upload."""

    def setUp(self):
        self.patient = User.objects.create(username='p2', mobile='9000000810')
        self.centre = Hospital.objects.create(
            name='Vijaya', city='Hindupur', mobile='9000000811',
            status='active', password='x', kind=Hospital.SCAN_CENTER)
        self.scan = Scan.objects.create(center=self.centre, name='CBC', price=300)
        self.booking = Booking.objects.create(
            user=self.patient, scan=self.scan, hospital=self.centre,
            date=timezone.localdate(), slot='09:00 AM', token='TW-RPT-9',
            status=Booking.COMPLETED)
        staff = User.objects.create(
            username='centre-staff', mobile='9000000812',
            role='hospital', last_name=str(self.centre.id))
        self.client = APIClient()
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Bearer {RefreshToken.for_user(staff).access_token}')

    @mock.patch('scans.views._notify_report_ready_async')
    def test_upload_dispatches_the_notification(self, mock_notify):
        r = self.client.post(f'/api/bookings/{self.booking.id}/reports/',
                             {'file': a_pdf()}, format='multipart')
        self.assertEqual(r.status_code, 201)
        mock_notify.assert_called_once()

    @mock.patch('scans.views._notify_report_ready_async', side_effect=RuntimeError('meta down'))
    def test_a_failing_notification_still_stores_the_report(self, _m):
        """A centre re-uploading because the response errored would store the
        patient's report twice."""
        with self.assertRaises(RuntimeError):
            self.client.post(f'/api/bookings/{self.booking.id}/reports/',
                             {'file': a_pdf()}, format='multipart')
        self.assertEqual(ScanReport.objects.count(), 1)


class ScanReportWhatsAppTests(TestCase):
    """The sender itself, not the dispatch.

    `_notify_report_ready_async` swallows what this raises, so a broken sender
    looks exactly like a working one from the endpoint: the message goes out
    and no audit row is written. That is how a `WhatsAppLog.objects.create()`
    with four non-existent kwargs survived — every test above patches the
    thread, so nothing ever called this.
    """

    def setUp(self):
        self.patient = User.objects.create(
            username='p3', mobile='9000000820', first_name='Rahul')
        self.centre = Hospital.objects.create(
            name='Vijaya', city='Hindupur', mobile='9000000821',
            status='active', password='x', kind=Hospital.SCAN_CENTER)
        self.scan = Scan.objects.create(center=self.centre, name='MRI Brain', price=4500)
        self.booking = Booking.objects.create(
            user=self.patient, scan=self.scan, hospital=self.centre,
            date=timezone.localdate(), slot='09:00 AM', token='TW-RPT-20',
            status=Booking.COMPLETED)

    def _send(self, success=True):
        with mock.patch('notifications.whatsapp.send_template',
                        return_value={'success': success, 'message_id': 'wamid.9',
                                      'error': None if success else '132001'}) as st:
            send_scan_report_ready(self.booking)
        return st

    def test_it_sends_the_report_template_and_logs_the_send(self):
        st = self._send()
        params = st.call_args.kwargs['params']
        # No link: the report is medical PII and a WhatsApp message forwards.
        self.assertNotIn('http', ' '.join(str(p) for p in params))
        self.assertEqual(params, ['Rahul', 'MRI Brain', 'Vijaya', 'TW-RPT-20'])

        log = WhatsAppLog.objects.get()
        self.assertEqual(log.event_type, 'scan_report_ready')
        self.assertEqual(log.status, 'sent')
        self.assertEqual(log.booking, self.booking)
        self.assertEqual(log.wa_message_id, 'wamid.9')

    def test_a_refused_send_is_recorded_not_swallowed(self):
        self._send(success=False)
        log = WhatsAppLog.objects.get()
        self.assertEqual(log.status, 'failed')
        self.assertEqual(log.error, '132001')

    def test_an_opted_out_patient_is_not_messaged(self):
        self.patient.whatsapp_opt_in = False
        self.patient.save(update_fields=['whatsapp_opt_in'])
        st = self._send()
        self.assertFalse(st.called)
        self.assertFalse(WhatsAppLog.objects.exists())

    def test_a_booking_for_someone_else_still_messages_the_account_holder(self):
        # Item 28 claim 4: the body says "open TokenWalla to view it" and only
        # the booker's account can, and booked_for_mobile is unverified
        # checkout input — so the beneficiary's number is never the recipient.
        self.booking.booked_for_name = 'Lakshmi'
        self.booking.booked_for_mobile = '9000000999'
        self.booking.save(update_fields=['booked_for_name', 'booked_for_mobile'])
        st = self._send()
        self.assertEqual(st.call_args.kwargs['to_mobile'], self.patient.mobile)
        self.assertEqual(st.call_args.kwargs['params'][0], 'Rahul')
