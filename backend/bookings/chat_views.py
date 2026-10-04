"""
Booking chat — the patient asks, the hospital answers, both on one booking.

Why a thread per BOOKING and not per patient: every question a patient actually
asks is about a specific appointment ("do I need to fast?", "is Dr. Rao running
late?", "where is the refund?"), so a thread scoped to the booking starts with
the token, the slot and the provider already established. It also gives access
control a single, already-trusted answer: the two parties to a booking are the
patient who owns it and the hospital that will see them, which is exactly the
allow-list `scans.views._may_see_report` landed for reports.

Shapes (all additive — no installed app build calls any of these):

    GET  /api/bookings/<pk>/messages/        → thread + can_post
    POST /api/bookings/<pk>/messages/        → send one message
    GET  /api/bookings/messages/threads/     → every thread the caller is party to

The threads endpoint is what drives the unread badge in BOTH front ends. It
exists so neither client has to ask per booking: the patient's bookings page and
the hospital dashboard each poll ONE request for every count they render.
"""
import logging
import threading
from datetime import timedelta

from django.db import transaction
from django.db.models import Count, OuterRef, Q, Subquery
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from .models import Booking, BookingMessage
from .serializers import BookingMessageSerializer

logger = logging.getLogger('tokenwalla')

# How long after the appointment the thread stays writable. A conversation has
# to close eventually — a booking from March is not a support channel, and an
# open text box on one invites a question nobody is watching for. Two weeks
# covers the real tail: a refund query, a report that came late, a follow-up
# about a prescription. Reading NEVER closes; the transcript stays visible to
# both sides for as long as the booking does.
CHAT_POST_WINDOW_DAYS = 14

# How far back the thread LIST looks. Same reasoning as the queue window in
# views.py: without a bound, a hospital that has been live for a year serialises
# every conversation it ever had on every poll of its dashboard.
CHAT_THREAD_LOOKBACK_DAYS = 60

# Hard cap on one page of threads. Ordered newest-message-first, so the cap
# drops the quietest conversations, never the live ones.
CHAT_THREAD_LIMIT = 100


# The acknowledgement a patient gets the moment they open a conversation.
#
# It exists because the alternative is silence: a patient types a question into
# a product they have no other channel into, and nothing comes back until a
# receptionist happens to look. One line that says "this arrived somewhere real"
# is the difference between waiting and wondering whether it sent at all.
#
# Two things it deliberately does NOT do:
#
#   * It does not promise a time. "We will reply within an hour" is a promise
#     the front desk never agreed to and cannot keep on a busy morning, and a
#     missed promise is worse than none. "As soon as they can" is true.
#   * It does not pretend to be a person. It is labelled as automatic in both
#     front ends, it never sends a push or a WhatsApp, and it never counts as an
#     unread reply — see _maybe_auto_acknowledge.
#
# It also points at the phone for anything urgent, because a chat thread is not
# an emergency channel and must never be mistaken for one.
AUTO_ACK_TEMPLATE = (
    'Thank you for your message 🙏 It has reached the front desk at {hospital}, '
    'and someone will reply here as soon as they can.\n\n'
    'This is an automatic acknowledgement — if your question is urgent, please '
    'call the hospital directly.'
)


def _hospital_id_for(user):
    """The hospital a staff account manages, or None.

    The id lives in User.last_name for role='hospital' accounts — the same
    convention bookings.views._get_user_hospital_id and every ownership check in
    this codebase already uses.
    """
    try:
        return int(user.last_name)
    except (ValueError, TypeError, AttributeError):
        return None


def _side_for(user, booking):
    """Which side of this booking's conversation the caller is on.

    Returns 'PATIENT', 'HOSPITAL', 'ADMIN' or None. None means "not a party to
    this booking" and every caller treats it as a 404, never a 403: a 403
    confirms the booking exists, which is a small leak on a guessable id.

    An admin is a THIRD thing on purpose. They may read any thread (support
    cannot help with a conversation it can't see) and, posting, they speak for
    the hospital — but they must not silently clear the hospital's unread
    counter by looking, which is why this is not folded into 'HOSPITAL'.
    """
    if not user or not user.is_authenticated:
        return None
    if booking.user_id == user.id:
        return BookingMessage.PATIENT
    if (getattr(user, 'role', None) == 'hospital'
            and _hospital_id_for(user) == booking.hospital_id):
        return BookingMessage.HOSPITAL
    if getattr(user, 'role', None) == 'admin' or user.is_staff:
        return 'ADMIN'
    return None


def _other_side(side):
    """Whose messages the given side is the READER of."""
    return (BookingMessage.HOSPITAL if side == BookingMessage.PATIENT
            else BookingMessage.PATIENT)


def _post_closed_reason(booking):
    """Why this thread is read-only, or '' when it is writable.

    Keyed off the appointment DATE rather than the status: a cancelled booking
    is precisely when a patient has something to ask (where is my refund?), and
    a completed one is when they ask about the report. What makes a thread dead
    is age, not outcome.
    """
    cutoff = timezone.localdate() - timedelta(days=CHAT_POST_WINDOW_DAYS)
    if booking.date and booking.date < cutoff:
        return (f'This conversation closed {CHAT_POST_WINDOW_DAYS} days after '
                f'the appointment. Please call the hospital directly.')
    return ''


def _notify_chat_message_async(message, side):
    """Tell the OTHER side a message arrived — off-thread, best-effort.

    THIS IS THE SEVENTH BACKGROUND THREAD IN THE CODEBASE, and like the other
    six it does a DB write (push prunes tokens Expo reports as dead, and the
    WhatsApp sender writes a `WhatsAppLog` row). Any test that reaches
    POST /api/bookings/<pk>/messages/ MUST patch
    `bookings.chat_views._notify_chat_message_async`, or the thread outlives the
    test, opens its own connection, and collides with a LATER, UNRELATED test's
    first write against the shared-cache in-memory SQLite. See CLAUDE.md.

    Both channels for a HOSPITAL reply, push only for a patient question — and
    that asymmetry is deliberate. The hospital end is a staff member in front
    of the dashboard, with an unread badge on the Messages tab and a 20s poll;
    the patient end is someone who bought on the website, has no app installed,
    and finds out when they next happen to look. WhatsApp is the only channel
    that reaches them, which is the same argument ROADMAP 14c settled for the
    pass nudge. Texting the front desk about something already on their screen
    is not.

    Each sender declines on its own terms (push on having no registered device,
    WhatsApp on `whatsapp_opt_in` and on the template not being approved yet),
    and neither failure may stop the other or fail the request — the message is
    already committed and visible in the thread.
    """
    def _run():
        from django.db import connection
        from notifications.push import push_chat_message
        from notifications.whatsapp import send_chat_reply
        try:
            try:
                push_chat_message(message, side)
            except Exception as exc:
                logger.warning('chat push failed for message %s: %s', message.id, exc)
            if side == BookingMessage.HOSPITAL:
                try:
                    send_chat_reply(message)
                except Exception as exc:
                    logger.warning('chat WhatsApp failed for message %s: %s',
                                   message.id, exc)
        finally:
            connection.close()

    threading.Thread(
        target=_run, name=f'chat-msg-{message.id}', daemon=True).start()


def _maybe_auto_acknowledge(booking, patient_message):
    """Post the thank-you, but only for the message that OPENS a conversation.

    "First message" means first on this booking's thread, not the patient's
    first ever: each booking is its own conversation, and a patient with a
    second appointment is opening a second one that nobody has looked at either.
    A reply the patient sends after staff have answered gets nothing — a human
    is already in the loop, and greeting them again would be noise.

    Three properties it must keep, each of which is a way this could mislead:

      * `read_at` is stamped NOW, so it never becomes an unread badge. The
        patient is looking at the thread they just typed into; a red "1" for a
        line the server wrote would be a notification about ourselves.
      * no push, no WhatsApp. `_notify_chat_message_async` is not called — the
        patient would get "💬 Hospital replied" for a message no hospital wrote.
      * it does not touch the HOSPITAL's unread count. The patient's question is
        still unanswered and still has to show up red on the dashboard.

    Serialised on the booking row, so a double-tap that lands two "first"
    messages at once produces one greeting rather than two.
    """
    greeting = AUTO_ACK_TEMPLATE.format(
        hospital=booking.hospital.name if booking.hospital_id else 'the hospital')

    with transaction.atomic():
        Booking.objects.select_for_update().filter(pk=booking.pk).first()
        prior = (BookingMessage.objects
                 .filter(booking=booking)
                 .exclude(pk=patient_message.pk))
        # Anything before this message — the patient's own earlier question, a
        # staff reply, or a greeting already posted — means the conversation is
        # open and needs no opening line.
        if prior.exists():
            return None
        return BookingMessage.objects.create(
            booking     = booking,
            sender      = None,          # nobody typed it
            sender_role = BookingMessage.HOSPITAL,
            is_auto     = True,
            body        = greeting,
            read_at     = timezone.now(),
        )


class ChatThrottle(UserRateThrottle):
    """A per-account cap on SENDING, on top of the global 300/minute.

    Chat is the first endpoint in the product where one authenticated user can
    write arbitrary text that another human is shown, so it is the first that
    can be used to flood someone. Keyed per account (UserRateThrottle), not per
    IP: a family sharing a connection must not share a cap.

    NOT ScopedRateThrottle, which is the trap here — it reads its scope from a
    `throttle_scope` attribute on the VIEW and silently throttles NOTHING when
    the view has none, so the cap reads as configured and applies to nobody.
    The rate lives in settings under DEFAULT_THROTTLE_RATES['chat'].

    On the cache rather than users.RateCounter: unlike the OTP caps this is
    anti-nuisance, not a security control — nothing is spent or unlocked by one
    extra message slipping through, so a read-modify-write race that costs or
    grants a single message does not matter.
    """
    scope = 'chat'


class BookingMessageListCreateView(APIView):
    """GET  /api/bookings/<pk>/messages/  — the thread
    POST /api/bookings/<pk>/messages/  — send one message
    """
    permission_classes = [IsAuthenticated]

    def get_throttles(self):
        # Reading is polled every few seconds while a thread is open; only the
        # write is capped.
        return [ChatThrottle()] if self.request.method == 'POST' else []

    def _booking(self, pk):
        return get_object_or_404(
            Booking.objects.select_related('user', 'hospital', 'doctor', 'scan'),
            pk=pk,
        )

    def get(self, request, pk):
        booking = self._booking(pk)
        side    = _side_for(request.user, booking)
        if side is None:
            return Response({'message': 'Not found.'}, status=404)

        # Opening the thread IS reading it, so stamp the other side's messages
        # here rather than asking the client to call a second endpoint it might
        # forget. One UPDATE with a WHERE clause: a no-op when nothing is
        # unread, which is the common case on a poll.
        #
        # Skipped for an admin on purpose — support reading a thread must not
        # clear the hospital's unread badge and hide a question from the people
        # who can actually answer it.
        if side in (BookingMessage.PATIENT, BookingMessage.HOSPITAL):
            BookingMessage.objects.filter(
                booking=booking,
                sender_role=_other_side(side),
                read_at__isnull=True,
            ).update(read_at=timezone.now())

        messages = booking.messages.select_related(
            'booking', 'booking__hospital', 'booking__user')
        closed = _post_closed_reason(booking)
        return Response({
            'booking': {
                'id':            booking.id,
                'token':         booking.token,
                'status':        booking.status,
                'date':          booking.date,
                'slot':          booking.slot,
                'patient_name':  booking.patient_display_name,
                'hospital_name': booking.hospital.name if booking.hospital_id else '',
                'provider_name': booking.provider_name,
            },
            # Which side the CALLER is, so the client aligns the bubbles without
            # re-deriving it from a cached user object that may be stale.
            'side':          side,
            'messages':      BookingMessageSerializer(messages, many=True).data,
            'can_post':      not closed,
            'closed_reason': closed,
        })

    def post(self, request, pk):
        booking = self._booking(pk)
        side    = _side_for(request.user, booking)
        if side is None:
            return Response({'message': 'Not found.'}, status=404)

        body = (request.data.get('body') or '').strip()
        if not body:
            return Response({'message': 'Type a message first.'}, status=400)
        if len(body) > BookingMessage.MAX_BODY_CHARS:
            return Response(
                {'message': f'Keep it under {BookingMessage.MAX_BODY_CHARS} '
                            f'characters.'},
                status=400,
            )

        closed = _post_closed_reason(booking)
        if closed:
            return Response({'message': closed}, status=403)

        # An admin writes AS the hospital: to the patient, support and the
        # front desk are one voice, and a third bubble colour nobody can reply
        # to would be worse than either.
        sender_role = (BookingMessage.PATIENT if side == BookingMessage.PATIENT
                       else BookingMessage.HOSPITAL)

        message = BookingMessage.objects.create(
            booking     = booking,
            sender      = request.user,
            sender_role = sender_role,
            body        = body,
        )

        # Already committed, so a slow or failing Expo call must never fail the
        # send — the sender would retry and the message would be stored twice.
        _notify_chat_message_async(message, sender_role)

        # The opening acknowledgement, if this message opened the conversation.
        # Deliberately NOT notified: see _maybe_auto_acknowledge.
        auto = (_maybe_auto_acknowledge(booking, message)
                if sender_role == BookingMessage.PATIENT else None)

        logger.info('Chat message %s on booking %s by %s (%s)%s',
                    message.id, booking.id, request.user.id, sender_role,
                    ' + auto-ack' if auto else '')
        data = BookingMessageSerializer(message).data
        # Returned alongside rather than instead: the client appends both, so
        # the greeting lands under the patient's own words immediately instead
        # of appearing up to one poll later. Additive — a client that ignores
        # the key behaves exactly as before.
        if auto:
            data['auto_reply'] = BookingMessageSerializer(auto).data
        return Response(data, status=201)


class MyChatThreadsView(APIView):
    """GET /api/bookings/messages/threads/

    Every conversation the caller is party to, newest message first, with the
    unread count for THEIR side. One request per poll, whichever front end is
    asking:

      * a patient gets their own bookings' threads,
      * a hospital account gets its own hospital's,
      * an admin gets a hospital's with ?hospital=<id> (and nothing without it,
        because "every thread in the product" is not a screen anyone needs).

    Bookings with no messages are omitted: this is a list of conversations, not
    of bookings, and the patient's page already has the bookings.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user     = request.user
        is_admin = getattr(user, 'role', None) == 'admin' or user.is_staff
        window   = timezone.localdate() - timedelta(days=CHAT_THREAD_LOOKBACK_DAYS)

        qs = Booking.objects.filter(date__gte=window)

        if getattr(user, 'role', None) == 'hospital':
            hospital_id = _hospital_id_for(user)
            if hospital_id is None:
                return Response({'threads': [], 'unread_total': 0})
            qs   = qs.filter(hospital_id=hospital_id)
            side = BookingMessage.HOSPITAL
        elif is_admin:
            hospital_id = request.query_params.get('hospital')
            if not hospital_id:
                return Response(
                    {'message': 'hospital query param is required.'}, status=400)
            qs   = qs.filter(hospital_id=hospital_id)
            side = BookingMessage.HOSPITAL
        else:
            qs   = qs.filter(user=user)
            side = BookingMessage.PATIENT

        # The preview is "what was last actually said", so the automatic
        # greeting is excluded: with it, a hospital's list would show
        # "You: Thank you for your message…" as the last line of a conversation
        # nobody has answered yet, which reads as handled.
        latest = (BookingMessage.objects
                  .filter(booking=OuterRef('pk'), is_auto=False)
                  .order_by('-created', '-id'))

        # Two aggregates over ONE relation — a single join, so they cannot
        # multiply each other. `unread` counts only what the CALLER has not
        # read, which is why the same endpoint serves both sides.
        qs = (qs
              .select_related('hospital', 'doctor', 'scan', 'user')
              .annotate(
                  message_count = Count('messages'),
                  unread        = Count('messages', filter=Q(
                      messages__sender_role=_other_side(side),
                      messages__read_at__isnull=True)),
                  last_body     = Subquery(latest.values('body')[:1]),
                  last_sender   = Subquery(latest.values('sender_role')[:1]),
                  last_at       = Subquery(latest.values('created')[:1]),
              )
              .filter(message_count__gt=0)
              .order_by('-last_at')[:CHAT_THREAD_LIMIT])

        threads = [{
            'booking_id':    b.id,
            'token':         b.token,
            'status':        b.status,
            'date':          b.date,
            'slot':          b.slot,
            'patient_name':  b.patient_display_name,
            'patient_mobile': b.patient_display_mobile if side == BookingMessage.HOSPITAL else '',
            'hospital_name': b.hospital.name if b.hospital_id else '',
            'provider_name': b.provider_name,
            'message_count': b.message_count,
            'unread':        b.unread,
            'last_body':     b.last_body or '',
            'last_sender':   b.last_sender or '',
            'last_at':       b.last_at,
        } for b in qs]

        return Response({
            'threads':      threads,
            # The badge number, pre-summed so neither client has to add up a
            # list it may have truncated.
            'unread_total': sum(t['unread'] for t in threads),
        })
