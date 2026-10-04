"""
Booking chat — who may read it, who may write it, and what "unread" means.

Everything here is an access-control test wearing a feature's clothes. A chat
thread is the first place in this product where one user's free text is shown to
another, so the questions that matter are:

  * can a stranger read a conversation they are not party to? (no — and the
    answer must be a 404, not a 403: a 403 confirms the booking exists)
  * can ANOTHER hospital's staff account read it? (no — the hospital id in
    User.last_name is the whole check, the same convention every ownership rule
    in this codebase uses)
  * does the unread count mean the same thing on both sides? (yes, mirrored)
  * does reading as support (admin) quietly clear the hospital's badge? (no —
    that would hide a question from the only people who can answer it)

Every test that POSTs patches `_notify_chat_message_async`. That is not
belt-and-braces: the thread it starts does a DB write, outlives the test, and
fails a LATER, UNRELATED test about one run in four. See CLAUDE.md.
"""
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings import chat_views
from bookings.chat_views import CHAT_POST_WINDOW_DAYS
from bookings.models import Booking, BookingMessage
from doctors.models import Doctor
from hospitals.models import Hospital
from notifications.models import WhatsAppLog

User = get_user_model()

# Every POST in this module goes through here. A lambda, not a Mock, so a stray
# assertion about call counts can't pass by accident.
NO_PUSH = mock.patch('bookings.chat_views._notify_chat_message_async',
                     lambda message, side: None)


class ChatWorldMixin:
    """Two hospitals, two patients, one booking each — the minimum shape that
    can tell "my thread" from "someone else's"."""

    def setUp(self):
        self.client = APIClient()
        # DRF throttle counters live in the cache, which the test runner does
        # NOT reset between tests — and the chat send cap is keyed on the user
        # pk, which SQLite hands back out after each rollback. Without this,
        # every POST in this module counts against ONE bucket and the module
        # starts 429ing itself somewhere around the twentieth test, on whichever
        # test happens to be there. Same reason tests_security.py clears it.
        cache.clear()

        self.hospital = Hospital.objects.create(
            name='Sri Sarwodhaya', city='Hindupur',
            mobile='9000000501', status='active', password='x')
        self.other_hospital = Hospital.objects.create(
            name='Rival Clinic', city='Hindupur',
            mobile='9000000502', status='active', password='x')

        self.doctor = Doctor.objects.create(
            name='Dr. Hari krishna', specialization='Orthopedic Surgeon',
            hospital=self.hospital, fee=200, max_per_slot=10,
            slots=['09:00 AM', '10:00 AM'])

        self.patient = User.objects.create(
            username='patient', mobile='9000000503', first_name='Rahul')
        self.stranger = User.objects.create(
            username='stranger', mobile='9000000504', first_name='Nobody')

        # Hospital staff accounts. The hospital they manage lives in last_name
        # as a STRING — that is the production convention, so the tests use it.
        self.staff = User.objects.create(
            username='frontdesk', mobile='9000000505', role='hospital',
            last_name=str(self.hospital.id))
        self.other_staff = User.objects.create(
            username='rivaldesk', mobile='9000000506', role='hospital',
            last_name=str(self.other_hospital.id))
        self.admin = User.objects.create(
            username='admin', mobile='9000000507', role='admin')

        self.today = timezone.localdate()
        self.booking = self.make_booking(token='TW-CHAT-1')

    def make_booking(self, *, token, date=None, user=None, hospital=None):
        return Booking.objects.create(
            user     = user or self.patient,
            doctor   = self.doctor,
            hospital = hospital or self.hospital,
            date     = date or self.today,
            slot     = '09:00 AM',
            token    = token,
            status   = Booking.CONFIRMED,
            amount   = 200,
        )

    def thread_url(self, booking=None):
        return f'/api/bookings/{(booking or self.booking).id}/messages/'

    def post_as(self, user, body, booking=None):
        self.client.force_authenticate(user=user)
        with NO_PUSH:
            return self.client.post(
                self.thread_url(booking), {'body': body}, format='json')

    def get_as(self, user, booking=None, **params):
        self.client.force_authenticate(user=user)
        return self.client.get(self.thread_url(booking), params)


class ChatAccessTests(ChatWorldMixin, TestCase):

    def test_patient_and_their_hospital_can_both_read_and_write(self):
        ask = self.post_as(self.patient, 'Do I need to fast before the visit?')
        self.assertEqual(ask.status_code, 201)
        self.assertEqual(ask.data['sender_role'], BookingMessage.PATIENT)
        # The patient signs as the person the appointment is for.
        self.assertEqual(ask.data['sender_name'], 'Rahul')

        reply = self.post_as(self.staff, 'No fasting needed. Please come 10 mins early.')
        self.assertEqual(reply.status_code, 201)
        self.assertEqual(reply.data['sender_role'], BookingMessage.HOSPITAL)
        # The hospital signs as the hospital, never as the receptionist.
        self.assertEqual(reply.data['sender_name'], 'Sri Sarwodhaya')

        read = self.get_as(self.patient)
        self.assertEqual(read.status_code, 200)
        bodies = [m['body'] for m in read.data['messages']]
        # Three, not two: the automatic acknowledgement sits between the
        # question and the human answer, which is where the patient saw it.
        self.assertEqual(len(bodies), 3)
        self.assertEqual(bodies[0], 'Do I need to fast before the visit?')
        self.assertTrue(bodies[1].startswith('Thank you for your message'))
        self.assertEqual(bodies[2], 'No fasting needed. Please come 10 mins early.')
        self.assertEqual([m['is_auto'] for m in read.data['messages']],
                         [False, True, False])
        self.assertEqual(read.data['side'], BookingMessage.PATIENT)
        self.assertEqual(read.data['booking']['token'], 'TW-CHAT-1')

    def test_a_stranger_gets_404_not_403(self):
        """404, because a 403 would confirm the booking id is real."""
        self.assertEqual(self.get_as(self.stranger).status_code, 404)
        self.assertEqual(self.post_as(self.stranger, 'hello').status_code, 404)

    def test_another_hospitals_staff_cannot_read_or_write(self):
        self.post_as(self.patient, 'private question')
        self.assertEqual(self.get_as(self.other_staff).status_code, 404)
        self.assertEqual(self.post_as(self.other_staff, 'butting in').status_code, 404)
        # Counting human messages, not rows: the patient's question also drew
        # the automatic acknowledgement. What matters is that the intruder's
        # words are nowhere.
        self.assertEqual(BookingMessage.objects.filter(is_auto=False).count(), 1)
        self.assertFalse(BookingMessage.objects.filter(body='butting in').exists())

    def test_anonymous_is_rejected(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get(self.thread_url()).status_code, 401)

    def test_staff_account_with_a_junk_hospital_id_is_not_a_party(self):
        """last_name is free text on the User model, so it can be anything. A
        staff row that doesn't parse must fail CLOSED rather than matching."""
        broken = User.objects.create(
            username='broken', mobile='9000000508', role='hospital', last_name='')
        self.assertEqual(self.get_as(broken).status_code, 404)

    def test_admin_may_read_and_writes_as_the_hospital(self):
        posted = self.post_as(self.admin, 'Support here — your refund is on its way.')
        self.assertEqual(posted.status_code, 201)
        self.assertEqual(posted.data['sender_role'], BookingMessage.HOSPITAL)
        self.assertEqual(posted.data['sender_name'], 'Sri Sarwodhaya')
        self.assertEqual(self.get_as(self.admin).data['side'], 'ADMIN')


class ChatUnreadTests(ChatWorldMixin, TestCase):

    def test_reading_marks_only_the_other_sides_messages(self):
        self.post_as(self.patient, 'question one')
        self.post_as(self.staff, 'answer one')

        # The hospital opens the thread: the PATIENT's message is now read, its
        # own reply is untouched (the patient hasn't looked yet).
        self.get_as(self.staff)
        self.assertIsNotNone(
            BookingMessage.objects.get(body='question one').read_at)
        self.assertIsNone(
            BookingMessage.objects.get(body='answer one').read_at)

        self.get_as(self.patient)
        self.assertIsNotNone(
            BookingMessage.objects.get(body='answer one').read_at)

    def test_admin_reading_does_not_clear_the_hospitals_unread(self):
        """Support must be able to look without hiding the question from the
        people who can answer it."""
        self.post_as(self.patient, 'still unanswered')
        self.get_as(self.admin)
        self.assertIsNone(
            BookingMessage.objects.get(body='still unanswered').read_at)

    def test_threads_endpoint_mirrors_the_count_for_each_side(self):
        self.post_as(self.patient, 'q1')
        self.post_as(self.patient, 'q2')
        self.post_as(self.staff, 'a1')

        self.client.force_authenticate(user=self.staff)
        hosp = self.client.get('/api/bookings/messages/threads/')
        self.assertEqual(hosp.status_code, 200)
        self.assertEqual(len(hosp.data['threads']), 1)
        self.assertEqual(hosp.data['unread_total'], 2)          # the two questions
        self.assertEqual(hosp.data['threads'][0]['unread'], 2)
        # Four rows: q1, the acknowledgement, q2, a1. message_count is the
        # thread's true size; only the PREVIEW skips the automatic line.
        self.assertEqual(hosp.data['threads'][0]['message_count'], 4)
        self.assertEqual(hosp.data['threads'][0]['last_body'], 'a1')
        self.assertEqual(hosp.data['threads'][0]['last_sender'], BookingMessage.HOSPITAL)
        self.assertEqual(hosp.data['threads'][0]['booking_id'], self.booking.id)
        # Staff need to be able to ring the patient back.
        self.assertEqual(hosp.data['threads'][0]['patient_mobile'], '9000000503')

        self.client.force_authenticate(user=self.patient)
        pat = self.client.get('/api/bookings/messages/threads/')
        self.assertEqual(pat.data['unread_total'], 1)           # the one reply
        # A patient's own number is not news to them, and the hospital's list is
        # the only place a mobile belongs.
        self.assertEqual(pat.data['threads'][0]['patient_mobile'], '')

    def test_threads_omits_bookings_nobody_has_written_on(self):
        self.make_booking(token='TW-CHAT-QUIET')
        self.post_as(self.patient, 'only on the first booking')

        self.client.force_authenticate(user=self.patient)
        data = self.client.get('/api/bookings/messages/threads/').data
        self.assertEqual([t['token'] for t in data['threads']], ['TW-CHAT-1'])

    def test_threads_are_scoped_to_the_caller(self):
        """A patient sees their own, a hospital sees its own, and neither sees
        the other hospital's conversation."""
        rival_booking = self.make_booking(
            token='TW-CHAT-RIVAL', user=self.stranger, hospital=self.other_hospital)
        self.post_as(self.stranger, 'rival question', booking=rival_booking)
        self.post_as(self.patient, 'my question')

        self.client.force_authenticate(user=self.staff)
        mine = self.client.get('/api/bookings/messages/threads/').data
        self.assertEqual([t['token'] for t in mine['threads']], ['TW-CHAT-1'])

        self.client.force_authenticate(user=self.patient)
        pat = self.client.get('/api/bookings/messages/threads/').data
        self.assertEqual([t['token'] for t in pat['threads']], ['TW-CHAT-1'])

    def test_admin_threads_need_a_hospital_param(self):
        self.post_as(self.patient, 'q')
        self.client.force_authenticate(user=self.admin)
        self.assertEqual(
            self.client.get('/api/bookings/messages/threads/').status_code, 400)
        scoped = self.client.get(
            '/api/bookings/messages/threads/', {'hospital': self.hospital.id})
        self.assertEqual(scoped.status_code, 200)
        self.assertEqual(len(scoped.data['threads']), 1)

    def test_threads_are_newest_conversation_first(self):
        second = self.make_booking(token='TW-CHAT-2')
        self.post_as(self.patient, 'older', booking=self.booking)
        self.post_as(self.patient, 'newer', booking=second)

        self.client.force_authenticate(user=self.staff)
        data = self.client.get('/api/bookings/messages/threads/').data
        self.assertEqual([t['token'] for t in data['threads']],
                         ['TW-CHAT-2', 'TW-CHAT-1'])


class ChatPostRulesTests(ChatWorldMixin, TestCase):

    def test_blank_and_whitespace_only_are_refused(self):
        for body in ('', '   ', '\n\t'):
            with self.subTest(body=repr(body)):
                self.assertEqual(self.post_as(self.patient, body).status_code, 400)
        self.assertEqual(BookingMessage.objects.count(), 0)

    def test_body_is_trimmed(self):
        posted = self.post_as(self.patient, '  spaced out  ')
        self.assertEqual(posted.data['body'], 'spaced out')

    def test_over_the_length_cap_is_refused(self):
        too_long = 'x' * (BookingMessage.MAX_BODY_CHARS + 1)
        self.assertEqual(self.post_as(self.patient, too_long).status_code, 400)
        at_the_cap = 'y' * BookingMessage.MAX_BODY_CHARS
        self.assertEqual(self.post_as(self.patient, at_the_cap).status_code, 201)

    def test_an_old_booking_is_read_only_for_both_sides(self):
        """Age closes a thread, not outcome — see _post_closed_reason."""
        old = self.make_booking(
            token='TW-CHAT-OLD',
            date=self.today - timedelta(days=CHAT_POST_WINDOW_DAYS + 1))
        BookingMessage.objects.create(
            booking=old, sender=self.patient,
            sender_role=BookingMessage.PATIENT, body='asked back then')

        read = self.get_as(self.patient, booking=old)
        self.assertEqual(read.status_code, 200)          # still readable
        self.assertFalse(read.data['can_post'])
        self.assertTrue(read.data['closed_reason'])
        self.assertEqual(len(read.data['messages']), 1)

        self.assertEqual(self.post_as(self.patient, 'late question', booking=old).status_code, 403)
        self.assertEqual(self.post_as(self.staff, 'late answer', booking=old).status_code, 403)

    def test_a_cancelled_booking_stays_open(self):
        """The refund question is the single most likely thing a patient asks,
        and it only ever happens on a cancelled booking."""
        self.booking.status = Booking.CANCELLED
        self.booking.save(update_fields=['status'])
        posted = self.post_as(self.patient, 'When does my refund land?')
        self.assertEqual(posted.status_code, 201)
        self.assertTrue(self.get_as(self.patient).data['can_post'])

    def test_a_deleted_staff_account_does_not_turn_their_replies_into_the_patients(self):
        """sender is SET_NULL; sender_role is what the transcript is read from.
        Without the stored column, every reply would re-render as the patient's
        own the moment a receptionist left."""
        self.post_as(self.staff, 'This is the hospital speaking.')
        self.staff.delete()

        message = BookingMessage.objects.get()
        self.assertIsNone(message.sender_id)
        self.assertEqual(message.sender_role, BookingMessage.HOSPITAL)
        self.assertEqual(
            self.get_as(self.patient).data['messages'][0]['sender_name'],
            'Sri Sarwodhaya')

    def test_a_message_survives_in_order_and_fires_one_notification(self):
        """The push is the 7th background thread in the codebase; this pins that
        the POST path actually calls it, once, with the sender's side."""
        self.client.force_authenticate(user=self.patient)
        with mock.patch('bookings.chat_views._notify_chat_message_async') as notify:
            self.client.post(self.thread_url(), {'body': 'ping'}, format='json')
        self.assertEqual(notify.call_count, 1)
        message, side = notify.call_args[0]
        self.assertEqual(message.body, 'ping')
        self.assertEqual(side, BookingMessage.PATIENT)


class ChatThrottleTests(ChatWorldMixin, TestCase):

    def test_sending_is_capped_per_account(self):
        """20/minute, from settings. Pinned because the cap is the only thing
        standing between one account and a flood of text at another human —
        and because a throttle that silently stops being applied looks exactly
        like a throttle that is working."""
        self.client.force_authenticate(user=self.patient)
        with NO_PUSH:
            codes = [
                self.client.post(
                    self.thread_url(), {'body': f'message {i}'}, format='json'
                ).status_code
                for i in range(21)
            ]
        self.assertEqual(codes[:20], [201] * 20)
        self.assertEqual(codes[20], 429)

    def test_reading_is_not_capped(self):
        """The thread is POLLED while it is open — a read cap would break the
        feature it protects."""
        self.client.force_authenticate(user=self.patient)
        codes = {self.client.get(self.thread_url()).status_code for _ in range(25)}
        self.assertEqual(codes, {200})


class ChatNotificationTests(ChatWorldMixin, TestCase):
    """What leaves the building when a message is sent.

    These call the notify helper's INNER work directly rather than letting the
    endpoint start a thread — a thread in a test is the flake documented in
    CLAUDE.md, and what matters here is the routing decision, not the
    threading. The endpoint's own call is pinned separately above
    (`test_a_message_survives_in_order_and_fires_one_notification`).
    """

    def _message(self, side, body='No fasting needed.'):
        return BookingMessage.objects.create(
            booking=self.booking,
            sender=self.staff if side == BookingMessage.HOSPITAL else self.patient,
            sender_role=side,
            body=body,
        )

    def _dispatch(self, message, side):
        """Run the thread body inline, with the real senders patched."""
        with mock.patch('notifications.push.push_chat_message') as push, \
             mock.patch('notifications.whatsapp.send_chat_reply') as whatsapp, \
             mock.patch('threading.Thread') as thread:
            chat_views._notify_chat_message_async(message, side)
            # One thread, started once — and then run its target here.
            self.assertEqual(thread.call_count, 1)
            thread.call_args.kwargs['target']()
        return push, whatsapp

    def test_a_hospital_reply_goes_out_on_both_channels(self):
        push, whatsapp = self._dispatch(
            self._message(BookingMessage.HOSPITAL), BookingMessage.HOSPITAL)
        self.assertEqual(push.call_count, 1)
        self.assertEqual(whatsapp.call_count, 1)

    def test_a_patient_question_gets_push_only(self):
        """No WhatsApp to the front desk: the dashboard already shows an unread
        badge, and texting staff about what is on their screen is noise."""
        push, whatsapp = self._dispatch(
            self._message(BookingMessage.PATIENT, 'Do I need to fast?'),
            BookingMessage.PATIENT)
        self.assertEqual(push.call_count, 1)
        whatsapp.assert_not_called()

    def test_a_failing_push_does_not_stop_the_whatsapp(self):
        """Two best-effort channels; neither may take the other down."""
        message = self._message(BookingMessage.HOSPITAL)
        with mock.patch('notifications.push.push_chat_message',
                        side_effect=RuntimeError('expo down')), \
             mock.patch('notifications.whatsapp.send_chat_reply') as whatsapp, \
             mock.patch('threading.Thread') as thread:
            chat_views._notify_chat_message_async(message, BookingMessage.HOSPITAL)
            thread.call_args.kwargs['target']()
        self.assertEqual(whatsapp.call_count, 1)

    def test_a_failing_whatsapp_is_swallowed(self):
        message = self._message(BookingMessage.HOSPITAL)
        with mock.patch('notifications.push.push_chat_message'), \
             mock.patch('notifications.whatsapp.send_chat_reply',
                        side_effect=RuntimeError('meta down')), \
             mock.patch('threading.Thread') as thread:
            chat_views._notify_chat_message_async(message, BookingMessage.HOSPITAL)
            # Must not raise: the message is already committed and in the thread.
            thread.call_args.kwargs['target']()


class ChatWhatsAppSenderTests(ChatWorldMixin, TestCase):
    """The sender itself — params, opt-out, and the log row."""

    def _reply(self, body='No fasting needed.'):
        return BookingMessage.objects.create(
            booking=self.booking, sender=self.staff,
            sender_role=BookingMessage.HOSPITAL, body=body)

    def test_the_params_are_in_the_documented_order(self):
        from notifications.whatsapp import send_chat_reply
        with mock.patch('notifications.whatsapp.send_template',
                        return_value={'success': True, 'message_id': 'wamid.1',
                                      'error': None}) as send:
            send_chat_reply(self._reply())

        kwargs = send.call_args.kwargs
        self.assertEqual(kwargs['params'],
                         ['Rahul', 'Sri Sarwodhaya', 'TW-CHAT-1',
                          'No fasting needed.'])
        self.assertEqual(kwargs['to_mobile'], '9000000503')

    def test_a_multiline_reply_is_flattened_before_meta_sees_it(self):
        """Meta rejects a body param containing a newline, a tab or four
        consecutive spaces — and a receptionist pressing Enter mid-reply is the
        normal case, not the edge one."""
        from notifications.whatsapp import send_chat_reply
        with mock.patch('notifications.whatsapp.send_template',
                        return_value={'success': True, 'message_id': 'wamid.2',
                                      'error': None}) as send:
            send_chat_reply(self._reply('Line one\nLine two\t\tand    more'))

        body_param = send.call_args.kwargs['params'][3]
        for forbidden in ('\n', '\t', '    '):
            self.assertNotIn(forbidden, body_param)

    def test_a_long_reply_is_truncated_not_rejected(self):
        from notifications.whatsapp import send_chat_reply
        with mock.patch('notifications.whatsapp.send_template',
                        return_value={'success': True, 'message_id': 'w', 'error': None}) as send:
            send_chat_reply(self._reply('x' * 500))
        self.assertLessEqual(len(send.call_args.kwargs['params'][3]), 160)

    def test_an_opted_out_patient_is_not_texted(self):
        from notifications.whatsapp import send_chat_reply
        self.patient.whatsapp_opt_in = False
        self.patient.save(update_fields=['whatsapp_opt_in'])
        # Re-read the booking so the sender sees the saved flag.
        booking = Booking.objects.select_related('user', 'hospital').get(pk=self.booking.pk)
        message = BookingMessage.objects.create(
            booking=booking, sender=self.staff,
            sender_role=BookingMessage.HOSPITAL, body='hello')

        with mock.patch('notifications.whatsapp.send_template') as send:
            send_chat_reply(message)
        send.assert_not_called()
        self.assertEqual(WhatsAppLog.objects.count(), 0)

    def test_an_unapproved_template_writes_a_failed_row_and_raises_nothing(self):
        """The state this ships in: §18 is not submitted yet, so every send
        comes back failed. That must be a log row, not an exception."""
        from notifications.whatsapp import send_chat_reply
        with mock.patch('notifications.whatsapp.send_template',
                        return_value={'success': False, 'message_id': None,
                                      'error': 'Template name does not exist'}):
            send_chat_reply(self._reply())

        row = WhatsAppLog.objects.get()
        self.assertEqual(row.event_type, 'chat_reply')
        self.assertEqual(row.status, 'failed')
        self.assertEqual(row.booking_id, self.booking.id)
        # And the choice is registered, so the admin's filter can see it.
        self.assertIn('chat_reply', dict(WhatsAppLog.EVENT_CHOICES))


class ChatAutoAcknowledgementTests(ChatWorldMixin, TestCase):
    """The thank-you a patient gets for opening a conversation.

    Every test here is really the same question asked five ways: can this line
    be mistaken for a human reply? If it can — if it buzzes a phone, raises a
    badge, or makes the dashboard look answered — it is worse than the silence
    it replaces, because the patient stops waiting for a real answer.
    """

    def _bodies(self, booking=None):
        return list(BookingMessage.objects
                    .filter(booking=booking or self.booking)
                    .order_by('created', 'id')
                    .values_list('body', flat=True))

    def test_the_first_patient_message_is_acknowledged_at_once(self):
        posted = self.post_as(self.patient, 'Do I need to fast before the visit?')
        self.assertEqual(posted.status_code, 201)

        auto = BookingMessage.objects.get(is_auto=True)
        self.assertIn('Thank you for your message', auto.body)
        self.assertIn('Sri Sarwodhaya', auto.body)          # named, so it reads as theirs
        self.assertIn('automatic acknowledgement', auto.body.lower())
        self.assertIn('call the hospital', auto.body.lower())
        # It speaks for the hospital but nobody typed it.
        self.assertEqual(auto.sender_role, BookingMessage.HOSPITAL)
        self.assertIsNone(auto.sender_id)

        # Returned with the 201 so it lands under the patient's own words
        # straight away rather than one poll later.
        self.assertEqual(posted.data['auto_reply']['id'], auto.id)
        self.assertTrue(posted.data['auto_reply']['is_auto'])

    def test_it_promises_no_response_time(self):
        """A promise the front desk never made is a promise we will break on a
        busy morning."""
        self.post_as(self.patient, 'question')
        body = BookingMessage.objects.get(is_auto=True).body.lower()
        for promise in ('within', 'minutes', 'hours', '24', 'shortly', 'immediately'):
            self.assertNotIn(promise, body)

    def test_it_is_signed_as_automatic_not_as_the_hospital(self):
        self.post_as(self.patient, 'question')
        read = self.get_as(self.patient)
        auto = [m for m in read.data['messages'] if m['is_auto']][0]
        self.assertEqual(auto['sender_name'], 'Automatic reply')
        human = [m for m in read.data['messages'] if not m['is_auto']][0]
        self.assertEqual(human['sender_name'], 'Rahul')

    def test_it_never_becomes_an_unread_badge_for_the_patient(self):
        """The patient is looking at the thread they just typed into. A red "1"
        for a line the server wrote is a notification about ourselves."""
        self.post_as(self.patient, 'question')
        self.assertIsNotNone(BookingMessage.objects.get(is_auto=True).read_at)

        self.client.force_authenticate(user=self.patient)
        data = self.client.get('/api/bookings/messages/threads/').data
        self.assertEqual(data['unread_total'], 0)

    def test_it_does_not_answer_the_question_for_the_hospital(self):
        """The patient's question must still be unread, and the dashboard's
        preview must still show the QUESTION — not our own greeting, which
        would read as a conversation already handled."""
        self.post_as(self.patient, 'Do I need to fast?')

        self.client.force_authenticate(user=self.staff)
        data = self.client.get('/api/bookings/messages/threads/').data
        thread = data['threads'][0]
        self.assertEqual(data['unread_total'], 1)
        self.assertEqual(thread['unread'], 1)
        self.assertEqual(thread['last_body'], 'Do I need to fast?')
        self.assertEqual(thread['last_sender'], BookingMessage.PATIENT)

    def test_it_sends_no_push_and_no_whatsapp(self):
        """"💬 Sri Sarwodhaya replied" for a message no one there wrote is the
        single most misleading thing this feature could do."""
        self.client.force_authenticate(user=self.patient)
        with mock.patch('bookings.chat_views._notify_chat_message_async') as notify:
            self.client.post(self.thread_url(), {'body': 'first'}, format='json')
        # Exactly one dispatch — the patient's question to the hospital.
        self.assertEqual(notify.call_count, 1)
        message, side = notify.call_args[0]
        self.assertFalse(message.is_auto)
        self.assertEqual(side, BookingMessage.PATIENT)

    def test_only_the_message_that_opens_the_thread_gets_one(self):
        self.post_as(self.patient, 'first question')
        self.post_as(self.patient, 'second question')
        self.assertEqual(BookingMessage.objects.filter(is_auto=True).count(), 1)
        self.assertEqual(self._bodies()[0], 'first question')
        self.assertTrue(self._bodies()[1].startswith('Thank you'))
        self.assertEqual(self._bodies()[2], 'second question')

    def test_a_reply_to_the_hospital_gets_none(self):
        """Staff opened the conversation, so a human is already in it."""
        self.post_as(self.staff, 'Your appointment is confirmed for 9:30.')
        self.post_as(self.patient, 'Thank you — should I fast?')
        self.assertEqual(BookingMessage.objects.filter(is_auto=True).count(), 0)

    def test_the_hospital_opening_a_thread_gets_none(self):
        self.post_as(self.staff, 'Please come 10 minutes early.')
        self.assertEqual(BookingMessage.objects.filter(is_auto=True).count(), 0)

    def test_each_booking_is_its_own_conversation(self):
        """A second appointment is a second thread nobody has looked at either."""
        second = self.make_booking(token='TW-CHAT-2ND')
        self.post_as(self.patient, 'about the first one')
        self.post_as(self.patient, 'about the second one', booking=second)
        self.assertEqual(
            BookingMessage.objects.filter(is_auto=True, booking=self.booking).count(), 1)
        self.assertEqual(
            BookingMessage.objects.filter(is_auto=True, booking=second).count(), 1)

    def test_a_double_tap_produces_one_greeting(self):
        """Two "first" messages landing together must not greet twice."""
        self.client.force_authenticate(user=self.patient)
        with NO_PUSH:
            self.client.post(self.thread_url(), {'body': 'tap one'}, format='json')
            self.client.post(self.thread_url(), {'body': 'tap two'}, format='json')
        self.assertEqual(BookingMessage.objects.filter(is_auto=True).count(), 1)

    def test_an_admin_posting_as_support_does_not_trigger_one(self):
        self.post_as(self.admin, 'Support here about your refund.')
        self.assertEqual(BookingMessage.objects.filter(is_auto=True).count(), 0)
