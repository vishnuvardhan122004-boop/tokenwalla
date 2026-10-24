"""send_doctor_delay_alert: param order, opt-out, and the 15-minute
idempotency window that stops a receptionist's repeated nudge (10 -> 15 -> 20
minutes) from re-texting the same patient every time."""
from datetime import timedelta
from unittest import mock

from django.test import TestCase
from django.utils import timezone

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from notifications.models import WhatsAppLog
from notifications.push import _fmt_delay, push_doctor_arrived, push_doctor_delay
from notifications.whatsapp import send_doctor_delay_alert
from users.models import User

SENT = {'success': True, 'message_id': 'wamid.TEST', 'error': None}


class SendDoctorDelayAlertTests(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9000000401', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Anita Rao', specialization='GP',
            mobile='9000000402', fee=200, slots=['09:00 AM'])
        self.patient = User.objects.create(
            username='9000000403', mobile='9000000403', first_name='Rahul',
            role='patient')
        self.booking = Booking.objects.create(
            user=self.patient, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate(), slot='09:00 AM', token='TW-TEST-1',
            status=Booking.CONFIRMED,
        )

    @mock.patch('notifications.whatsapp.send_template', return_value=SENT)
    def test_sends_the_four_params_in_order(self, send):
        send_doctor_delay_alert(self.booking, 15, '09:15 AM')

        _, kwargs = send.call_args
        self.assertEqual(kwargs['template_name'], 'doctor_running_late')
        self.assertEqual(kwargs['to_mobile'], '9000000403')
        self.assertEqual(kwargs['params'], ['Rahul', 'Anita Rao', '15', '09:15 AM'])

    @mock.patch('notifications.whatsapp.send_template', return_value=SENT)
    def test_logs_a_sent_row_against_the_booking(self, send):
        send_doctor_delay_alert(self.booking, 15, '09:15 AM')

        log = WhatsAppLog.objects.get(booking=self.booking, event_type='doctor_delay')
        self.assertEqual(log.status, 'sent')
        self.assertEqual(log.wa_message_id, 'wamid.TEST')

    @mock.patch('notifications.whatsapp.send_template', return_value=SENT)
    def test_opted_out_patient_is_skipped(self, send):
        self.patient.whatsapp_opt_in = False
        self.patient.save(update_fields=['whatsapp_opt_in'])

        send_doctor_delay_alert(self.booking, 15, '09:15 AM')

        send.assert_not_called()
        self.assertFalse(WhatsAppLog.objects.filter(booking=self.booking).exists())

    @mock.patch('notifications.whatsapp.send_template', return_value=SENT)
    def test_a_second_nudge_within_15_minutes_does_not_re_send(self, send):
        send_doctor_delay_alert(self.booking, 15, '09:15 AM')
        send_doctor_delay_alert(self.booking, 20, '09:20 AM')  # bumped moments later

        send.assert_called_once()
        self.assertEqual(
            WhatsAppLog.objects.filter(booking=self.booking, event_type='doctor_delay').count(), 1)

    @mock.patch('notifications.whatsapp.send_template', return_value=SENT)
    def test_an_escalating_delay_re_sends_inside_the_window(self, send):
        """30 -> 60 has to reach the patient even two minutes later. Suppressing
        it leaves them believing 30 and arriving half an hour early — worse than
        a second text. doctors.views.set_delay sets escalated by comparing
        against the stored value."""
        send_doctor_delay_alert(self.booking, 30, '09:30 AM')
        send_doctor_delay_alert(self.booking, 60, '10:00 AM', escalated=True)

        self.assertEqual(send.call_count, 2)
        self.assertEqual(send.call_args.kwargs['params'][2], '60')
        self.assertEqual(
            WhatsAppLog.objects.filter(booking=self.booking, event_type='doctor_delay').count(), 2)

    @mock.patch('notifications.whatsapp.send_template', return_value=SENT)
    def test_escalated_still_respects_the_patients_opt_out(self, send):
        """Bypassing the re-send guard must not bypass consent."""
        self.patient.whatsapp_opt_in = False
        self.patient.save(update_fields=['whatsapp_opt_in'])

        send_doctor_delay_alert(self.booking, 60, '10:00 AM', escalated=True)

        send.assert_not_called()

    @mock.patch('notifications.whatsapp.send_template', return_value=SENT)
    def test_a_nudge_after_the_window_sends_again(self, send):
        send_doctor_delay_alert(self.booking, 15, '09:15 AM')
        WhatsAppLog.objects.filter(booking=self.booking).update(
            created=timezone.now() - timedelta(minutes=16))

        send_doctor_delay_alert(self.booking, 20, '09:20 AM')

        self.assertEqual(send.call_count, 2)

    @mock.patch('notifications.whatsapp.send_template', return_value=SENT)
    def test_a_previously_failed_send_also_blocks_a_resend_inside_the_window(self, send):
        """The guard is 'don't spam', not 'retry until it lands' — a failed
        attempt (e.g. dev mode, no access token) still counts against the
        window rather than hammering Meta on every dashboard click."""
        WhatsAppLog.objects.create(booking=self.booking, event_type='doctor_delay', status='failed')

        send_doctor_delay_alert(self.booking, 15, '09:15 AM')

        send.assert_not_called()

    @mock.patch('notifications.whatsapp.send_template', return_value=SENT)
    def test_another_bookings_alert_is_unaffected_by_this_bookings_window(self, send):
        other_patient = User.objects.create(
            username='9000000404', mobile='9000000404', role='patient')
        other_booking = Booking.objects.create(
            user=other_patient, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate(), slot='09:00 AM', token='TW-TEST-2',
            status=Booking.CONFIRMED,
        )
        send_doctor_delay_alert(self.booking, 15, '09:15 AM')

        send_doctor_delay_alert(other_booking, 15, '09:15 AM')

        self.assertEqual(send.call_count, 2)


def _run_inline(target=None, name=None, daemon=None):
    """Stand-in for threading.Thread: .start() runs the target synchronously."""
    return mock.Mock(start=target)


class _BookingFixture(TestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9000000411', password='x')
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Anita Rao', specialization='GP',
            mobile='9000000412', fee=200, slots=['09:00 AM'])
        self.patient = User.objects.create(
            username='9000000413', mobile='9000000413', first_name='Rahul',
            role='patient')
        self.booking = Booking.objects.create(
            user=self.patient, doctor=self.doctor, hospital=self.hospital,
            date=timezone.localdate(), slot='09:00 AM', token='TW-TEST-2',
            status=Booking.CONFIRMED,
        )


class PushDelayCopyTests(_BookingFixture):
    """The timer goes to 3 hours, so '180 min' is the copy to get right. The
    WhatsApp template is untouched and keeps raw minutes (see the tests above)."""

    def test_fmt_delay_spells_out_hours(self):
        for minutes, text in ((15, '15 min'), (60, '1 hr'), (90, '1 hr 30 min'),
                              (180, '3 hr')):
            with self.subTest(minutes=minutes):
                self.assertEqual(_fmt_delay(minutes), text)

    @mock.patch('notifications.push.push_to_user')
    def test_delay_push_carries_duration_and_reason(self, push):
        push_doctor_delay(self.booking, 90, '10:30 AM', 'in surgery')

        body = push.call_args.kwargs['body']
        self.assertIn('~1 hr 30 min late (in surgery).', body)
        self.assertIn('around 10:30 AM', body)

    @mock.patch('notifications.push.push_to_user')
    def test_delay_push_without_a_reason_reads_as_before(self, push):
        push_doctor_delay(self.booking, 15, '09:15 AM')

        self.assertIn('~15 min late. Your token', push.call_args.kwargs['body'])

    @mock.patch('notifications.push.push_to_user')
    def test_each_delay_state_gets_its_own_panel_id(self, push):
        """The app's panel dedupes on appId; one id per booking dropped every push
        after the first, so a 15 -> 30 escalation never reached the panel."""
        ids = []
        for minutes, reason in ((15, ''), (30, ''), (30, 'in surgery'), (15, '')):
            push_doctor_delay(self.booking, minutes, '09:30 AM', reason)
            ids.append(push.call_args.kwargs['data']['appId'])

        self.assertEqual(len(set(ids)), 3)    # identical repeat (15 again) collapses
        self.assertEqual(ids[0], ids[3])

    @mock.patch('notifications.push.push_to_user')
    def test_arrived_push_goes_to_the_patient_with_its_own_type(self, push):
        push_doctor_arrived(self.booking)

        self.assertEqual(push.call_args.args[0], self.patient)
        self.assertEqual(push.call_args.kwargs['data']['type'], 'doctor_arrived')
        self.assertEqual(push.call_args.kwargs['role'], 'patient')
        self.assertIn('has arrived', push.call_args.kwargs['body'])


@mock.patch('django.db.connection')                       # never close the test connection
@mock.patch('doctors.views.threading.Thread', side_effect=_run_inline)
@mock.patch('notifications.whatsapp.send_doctor_delay_alert')
@mock.patch('notifications.push.push_doctor_arrived')
@mock.patch('notifications.push.push_doctor_delay')
class DispatchRoutingTests(_BookingFixture):
    """The broadcast thread runs inline here (CLAUDE.md trap 1)."""

    def test_arrived_is_push_only(self, push_delay, push_arrived, wa, thread, conn):
        from doctors.views import _dispatch_doctor_delay_notifications

        _dispatch_doctor_delay_notifications(self.doctor.id, 0, arrived=True)

        push_arrived.assert_called_once()
        push_delay.assert_not_called()
        wa.assert_not_called()      # no approved template for "arrived"

    def test_a_delay_sends_push_with_reason_and_whatsapp_without(
            self, push_delay, push_arrived, wa, thread, conn):
        from doctors.views import _dispatch_doctor_delay_notifications

        _dispatch_doctor_delay_notifications(
            self.doctor.id, 90, escalated=True, reason='surgery')

        args = push_delay.call_args.args
        self.assertEqual(args[1], 90)
        self.assertEqual(args[3], 'in surgery')        # key -> patient-facing text
        self.assertEqual(wa.call_args.args[1], 90)     # raw minutes for the template
        self.assertEqual(len(wa.call_args.args), 3)    # no reason slot in the template
        push_arrived.assert_not_called()
