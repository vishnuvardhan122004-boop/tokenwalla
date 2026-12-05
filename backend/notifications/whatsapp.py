"""
backend/notifications/whatsapp.py

Thin wrapper around Meta's WhatsApp Cloud API.
Never raises - callers should treat send_template() as fire-and-forget
and check the returned dict for success/failure, logging via WhatsAppLog.
"""
import io
import json
import math
import logging
import re
from datetime import timedelta

import requests
from django.conf import settings
from django.utils import timezone

from tokenwalla.utils import whatsapp_recipient

logger = logging.getLogger('tokenwalla')


def _graph_url(edge='messages'):
    version  = getattr(settings, 'WHATSAPP_API_VERSION', 'v21.0')
    phone_id = settings.WHATSAPP_PHONE_NUMBER_ID
    return f'https://graph.facebook.com/{version}/{phone_id}/{edge}'


def qr_png(value: str) -> bytes:
    """A QR code of `value` as a PNG."""
    import segno
    buf = io.BytesIO()
    segno.make(value, error='m').save(buf, kind='png', scale=12, border=4, dark='#111827')
    return buf.getvalue()


def booking_qr_value(booking) -> str:
    """The same JSON the website's BookingQR draws (bookingQrValue), so the
    hospital's scanner reads it the same way (QRScanner reads `token_code`)."""
    return json.dumps({
        'token_code': booking.token, 'doctor_name': booking.provider_name,
        'hospital': booking.hospital.name, 'date': str(booking.date), 'slot': booking.slot,
    }, separators=(',', ':'))


def one_line(text: str, limit: int = 220) -> str:
    """Squeeze free text into something Meta will accept as a template param.

    Meta rejects a body parameter containing a newline, a tab or four
    consecutive spaces, so any operator-typed field has to be flattened before
    it can be sent. `Scan.prep_instructions` is a TextField a centre fills in
    by hand — multi-line is the normal case there, not the edge case.

    Also ends the text with a sentence stop, because it sits mid-body in
    §14 and runs straight into the next sentence otherwise.
    """
    flat = ' '.join(str(text).split())
    if len(flat) > limit:
        flat = flat[:limit - 1].rstrip() + '…'
    if flat and flat[-1] not in '.!?…':
        flat += '.'
    return flat


def send_template(to_mobile: str, template_name: str, params: list, force: bool = False,
                  button_url_suffix: str = '', header_png: bytes = None,
                  lang: str = '') -> dict:
    """
    Sends an approved WhatsApp template message.

    to_mobile:     10-digit Indian mobile (no country code) - we prefix 91.
    template_name: exact approved template name in Meta Business Manager.
    params:        ordered list of strings filling {{1}}, {{2}}, ... in the template body.
    force:         bypass the DEBUG dev-mode stub below. Only `manage.py
                   send_test_whatsapp` — an explicit, developer-run credential/
                   template check — should ever pass this. Every other caller
                   is triggered by an ordinary booking/queue action and must
                   never reach the real Meta API from a local dev server, even
                   though `.env` (the same file Railway reads in production)
                   commonly carries the real production token: there's no
                   separate WhatsApp sandbox account, so an un-gated send here
                   means every local "Call Patient" or "Cancel" during a QA
                   pass texts a real phone.
    button_url_suffix: fills the {{1}} ending the first button's dynamic URL.
                   Only for a template approved WITH such a button — Meta
                   rejects the send on a component mismatch either way.
    header_png:    a PNG for the template's IMAGE header (§26). Uploaded to
                   Meta's own media store first, never to a public link, because
                   the picture is the patient's token.
    lang:          the template's language code; blank = WHATSAPP_TEMPLATE_LANG.

    Returns: {'success': bool, 'message_id': str|None, 'error': str|None}
    """
    token = getattr(settings, 'WHATSAPP_ACCESS_TOKEN', '')
    if not token:
        logger.warning('[notifications] WHATSAPP_ACCESS_TOKEN not set - skipping send (dev mode).')
        return {'success': False, 'message_id': None, 'error': 'WhatsApp not configured (dev mode).'}

    if settings.DEBUG and not force:
        logger.warning(
            '[notifications] DEBUG=True - skipping real WhatsApp send to ...%s '
            '(dev mode). Use `manage.py send_test_whatsapp` to send for real locally.',
            to_mobile.strip()[-4:],
        )
        return {'success': False, 'message_id': None, 'error': 'WhatsApp send skipped in DEBUG mode.'}

    # Length, not prefix — a valid Indian mobile can itself start with 91, and
    # the old `startswith('91')` check then sent Meta a 10-digit number it
    # cannot route, silently. See tokenwalla.utils.whatsapp_recipient.
    to = whatsapp_recipient(to_mobile)

    lang = lang or getattr(settings, 'WHATSAPP_TEMPLATE_LANG', 'en')

    components = [
        {
            'type': 'body',
            'parameters': [{'type': 'text', 'text': str(p)} for p in params],
        }
    ]
    image_failed = {'success': False, 'message_id': None, 'error': 'QR image upload failed.'}
    if header_png:
        try:
            up = requests.post(
                _graph_url('media'), headers={'Authorization': f'Bearer {token}'},
                data={'messaging_product': 'whatsapp', 'type': 'image/png'},
                files={'file': ('token.png', header_png, 'image/png')}, timeout=10,
            )
            media_id = up.json().get('id') if up.status_code == 200 else None
        except Exception as exc:
            logger.warning('[notifications] WhatsApp media upload exception: %s', exc)
            return image_failed
        if not media_id:
            logger.warning('[notifications] WhatsApp media upload failed: HTTP %s', up.status_code)
            return image_failed
        components.insert(0, {
            'type': 'header',
            'parameters': [{'type': 'image', 'image': {'id': media_id}}],
        })
    if button_url_suffix:
        components.append({
            'type': 'button', 'sub_type': 'url', 'index': '0',
            'parameters': [{'type': 'text', 'text': button_url_suffix}],
        })

    payload = {
        'messaging_product': 'whatsapp',
        'to': to,
        'type': 'template',
        'template': {
            'name': template_name,
            'language': {'code': lang},
            'components': components,
        },
    }

    try:
        resp = requests.post(
            _graph_url(),
            headers={
                'Authorization': f'Bearer {token}',
                'Content-Type': 'application/json',
            },
            json=payload,
            timeout=10,
        )
        data = resp.json()

        if resp.status_code == 200 and data.get('messages'):
            msg_id = data['messages'][0].get('id', '')
            logger.info('[notifications] WhatsApp sent to ...%s via %s (id=%s)', to[-4:], template_name, msg_id)
            return {'success': True, 'message_id': msg_id, 'error': None}

        error_msg = data.get('error', {}).get('message', f'HTTP {resp.status_code}')
        logger.warning('[notifications] WhatsApp send failed to ...%s: %s', to[-4:], error_msg)
        return {'success': False, 'message_id': None, 'error': error_msg}

    except Exception as exc:
        logger.exception('[notifications] WhatsApp send exception: %s', exc)
        return {'success': False, 'message_id': None, 'error': str(exc)}


def _send_shop_copy(booking, event, template, params):
    """ROADMAP 72b: the same approved template to the shop that booked for a
    walk-in customer, with the customer's name in {{1}}. Not gated on the
    customer's opt-in (the shop asked for it, like the hospital copy) and
    logged as its own row."""
    from .models import WhatsAppLog

    profile = getattr(booking.booked_by_shop, 'shop_profile', None)
    if not (booking.shop_whatsapp and profile):
        return
    result = send_template(to_mobile=profile.effective_whatsapp_mobile, template_name=template,
                           params=[booking.patient_display_name] + list(params[1:]))
    WhatsAppLog.objects.create(
        booking=booking, event_type=event,
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def send_booking_confirmation(booking):
    """booking: Booking instance with related doctor, hospital, user accessible."""
    from .models import WhatsAppLog

    user = booking.user
    patient_name = user.first_name or user.username
    # The "Book again" templates (§19, priority twin §20) take the same six
    # params plus the provider's public page as the button's URL suffix. Each
    # setting stays blank until Meta approves it, and blank keeps sending the
    # approved button-less one — so the approval order doesn't matter.
    template, suffix = settings.WHATSAPP_TEMPLATE_BOOKING_CONFIRM, ''
    priority = booking.is_priority and settings.WHATSAPP_TEMPLATE_PRIORITY_CONFIRM
    link_template = priority or settings.WHATSAPP_TEMPLATE_BOOKING_CONFIRM_LINK
    # §26: the token's QR as the picture on top, same six params. Not for a
    # priority seat, whose own wording is what reception has to see.
    qr_template = not priority and settings.WHATSAPP_TEMPLATE_BOOKING_CONFIRM_QR
    if link_template:
        template = link_template
        suffix = (f'scan-center/{booking.hospital_id}' if booking.is_scan
                  else f'doctor/{booking.doctor_id}')
    params = [
        patient_name,
        booking.provider_name,
        booking.hospital.name,
        str(booking.date),
        booking.slot,
        booking.token,
    ]
    if getattr(user, 'whatsapp_opt_in', True):
        def send(lang=''):
            result = {'success': False}
            if qr_template:
                result = send_template(to_mobile=user.mobile, template_name=qr_template, params=params,
                                       header_png=qr_png(booking_qr_value(booking)), lang=lang)
            if not result['success']:   # no QR template, or it failed: the message we always sent
                result = send_template(to_mobile=user.mobile, template_name=template, params=params,
                                       button_url_suffix=suffix, lang=lang)
            return result

        # ROADMAP 108: a desk walk-in or self check-in gets the hospital's own
        # language. A failed translation (not approved at Meta yet) is retried
        # in English, so the patient never gets nothing.
        lang = booking.hospital.message_language if booking.booked_via in ('desk', 'self') else ''
        result = send(lang if lang != 'en' else '')
        if not result['success'] and lang not in ('', 'en'):
            result = send()
        WhatsAppLog.objects.create(
            booking=booking,
            event_type='booking_confirmation',
            status='sent' if result['success'] else 'failed',
            wa_message_id=result.get('message_id') or '',
            error=result.get('error') or '',
        )
    _send_shop_copy(booking, 'shop_booking_confirmation', template, params)


def send_doctor_unavailable(booking):
    """Tell the patient their doctor is unavailable and they can reschedule free.

    Template body (see notifications/WHATSAPP_TEMPLATES.md) params:
      {{1}} patient name  {{2}} doctor  {{3}} hospital
      {{4}} date          {{5}} slot    {{6}} token
    """
    from .models import WhatsAppLog

    user = booking.user
    if not getattr(user, 'whatsapp_opt_in', True):
        return

    patient_name = user.first_name or user.username
    result = send_template(
        to_mobile=user.mobile,
        template_name=settings.WHATSAPP_TEMPLATE_DOCTOR_UNAVAILABLE,
        params=[
            patient_name,
            booking.provider_name,
            booking.hospital.name,
            str(booking.date),
            booking.slot,
            booking.token,
        ],
    )
    WhatsAppLog.objects.create(
        booking=booking,
        event_type='doctor_unavailable',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def send_hospital_new_booking(booking):
    """Alert the hospital team on WhatsApp that a new appointment was booked.

    Goes to the hospital's own number (booking.hospital.mobile), NOT the patient,
    so it is never gated on the patient's whatsapp_opt_in. This complements the
    Expo push the hospital app already receives — WhatsApp lands even when the
    hospital app is closed or the push token is stale.

    Template body (see notifications/WHATSAPP_TEMPLATES.md) params:
      {{1}} hospital name  {{2}} patient name   {{3}} patient mobile
      {{4}} doctor         {{5}} date           {{6}} slot          {{7}} token
    """
    from .models import WhatsAppLog

    hospital = booking.hospital
    if not hospital.mobile:
        return

    # Show the hospital who the appointment is *for* (the beneficiary when the
    # booking was made for someone else), and the best contact number for them.
    patient_name = booking.patient_display_name
    # Same seven params either way; only the sentence around them differs.
    # Branch on the BOOKING, not on hospital.kind — a hospital with an in-house
    # scanning wing (kind=HOSPITAL, svc_scans=True) takes scan bookings too, and
    # it is the booking that decides whether {{4}} is a doctor or a test.
    template = (settings.WHATSAPP_TEMPLATE_CENTRE_NEW_BOOKING if booking.is_scan
                else settings.WHATSAPP_TEMPLATE_HOSPITAL_NEW_BOOKING)
    result = send_template(
        to_mobile=hospital.mobile,
        template_name=template,
        params=[
            hospital.name,
            patient_name,
            booking.patient_display_mobile,
            booking.provider_name,
            str(booking.date),
            booking.slot,
            booking.token,
        ],
    )
    WhatsAppLog.objects.create(
        booking=booking,
        event_type='centre_new_booking' if booking.is_scan else 'hospital_new_booking',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def send_doctor_new_booking(booking):
    """Ping the DOCTOR's own WhatsApp that a patient has booked them.

    Opt-in by presence: no-ops unless the hospital put a number in
    `Doctor.whatsapp_number`. A blank field is the off switch — see the model.

    Reuses the already-approved `hospital_new_booking` template rather than
    waiting on a new Meta submission. This is safe here and ONLY here because
    all seven params carry the same meaning for a doctor as for the hospital
    team — the hazard the rest of this module warns about (see
    send_centre_payout_paid) is reusing an approved body whose params would be
    *meaningless*, not one whose params are identical. The cost is the body's
    closing line, which tells the reader to open the hospital app; a doctor has
    no login for it. Swap `WHATSAPP_TEMPLATE_DOCTOR_NEW_BOOKING` to a
    doctor-worded template once one is approved — the params are unchanged, so
    that is a settings change, not a code change.

    Not gated on the patient's `whatsapp_opt_in`: that flag governs messages to
    the patient, and this is the provider's own operational alert — the same
    reasoning as send_hospital_new_booking, which already sends this exact
    content (patient name and mobile included) to the hospital's number.
    """
    from .models import WhatsAppLog

    doctor = booking.doctor
    # A scan booking has no doctor, and there is nothing to send to when the
    # hospital never filled the field in.
    if booking.is_scan or not doctor or not doctor.whatsapp_number:
        return

    result = send_template(
        to_mobile=doctor.whatsapp_number,
        template_name=settings.WHATSAPP_TEMPLATE_DOCTOR_NEW_BOOKING,
        params=[
            booking.hospital.name,
            booking.patient_display_name,
            booking.patient_display_mobile,
            booking.provider_name,
            str(booking.date),
            booking.slot,
            booking.token,
        ],
    )
    WhatsAppLog.objects.create(
        booking=booking,
        event_type='doctor_new_booking',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def send_appointment_reminder(booking):
    from .models import WhatsAppLog

    user = booking.user
    if not getattr(user, 'whatsapp_opt_in', True):
        return

    patient_name = user.first_name or user.username
    result = send_template(
        to_mobile=user.mobile,
        template_name=settings.WHATSAPP_TEMPLATE_REMINDER,
        params=[
            patient_name,
            booking.provider_name,
            booking.hospital.name,
            str(booking.date),
            booking.slot,
            booking.token,
        ],
    )
    WhatsAppLog.objects.create(
        booking=booking,
        event_type='appointment_reminder',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )
    if result['success']:
        booking.reminder_sent = True
        booking.save(update_fields=['reminder_sent'])


def send_booking_cancelled(booking, refund_info=None, pass_result=None):
    """Confirm a cancellation to the patient, in writing, with the refund amount.

    Money moved on this one and the tiered percentage is rarely 100%, so the
    patient needs a durable record — a push can be missed or cleared, and this is
    the notification most likely to turn into a support conversation.

    The refund line is a SINGLE template param ({{6}}): Meta templates are fixed
    text, so a conditional sentence has to be pre-rendered here rather than
    branched inside the template.

    Template body (see notifications/WHATSAPP_TEMPLATES.md) params:
      {{1}} patient name  {{2}} doctor  {{3}} hospital  {{4}} date
      {{5}} token         {{6}} refund line
    """
    from .models import WhatsAppLog

    user = booking.user

    # {{6}} is pre-rendered free text, so the pass sentence rides along without
    # needing a second Meta template — see payments.pass_utils.cancellation_line.
    from payments.pass_utils import cancellation_line

    info = refund_info or {}
    pass_line = cancellation_line(pass_result).rstrip('.')
    if info.get('refunded'):
        refund_line = f'A refund of ₹{info.get("amount", "0")} will reach you in 5-7 working days'
        if pass_line:
            refund_line += f'. {pass_line}'
    elif pass_line:
        # A pass visit costs ₹0 — "no refund was due" would be the only thing
        # this message said, and the patient would think the visit was lost.
        refund_line = pass_line
    else:
        refund_line = 'No refund was due on this booking'

    params = [
        user.first_name or user.username,
        booking.provider_name,
        booking.hospital.name,
        str(booking.date),
        booking.token,
        refund_line,
    ]
    template = settings.WHATSAPP_TEMPLATE_BOOKING_CANCELLED
    _send_shop_copy(booking, 'shop_booking_cancelled', template, params)

    if getattr(user, 'whatsapp_opt_in', True):
        if booking.booked_by_shop_id and info.get('refunded'):
            # The shop paid, so the refund goes back to it, not to the customer.
            shop = getattr(booking.booked_by_shop, 'shop_profile', None)
            params[5] = (f'The ₹{info.get("amount", "0")} refund goes back to '
                         f'{shop.shop_name if shop else "the shop"}, who booked this token')
            if pass_line:
                params[5] += f'. {pass_line}'
        result = send_template(to_mobile=user.mobile, template_name=template, params=params)
        WhatsAppLog.objects.create(
            booking=booking,
            event_type='booking_cancelled',
            status='sent' if result['success'] else 'failed',
            wa_message_id=result.get('message_id') or '',
            error=result.get('error') or '',
        )


def send_booking_no_show(booking):
    """Tell the patient their booking was marked a no-show.

    Terminal and non-refundable, and the patient was by definition not present to
    be told in person — so this is the state most often disputed later. WhatsApp
    leaves the timestamped record that settles it.

    Template body (see notifications/WHATSAPP_TEMPLATES.md) params:
      {{1}} patient name  {{2}} doctor  {{3}} hospital  {{4}} date  {{5}} token
    """
    from .models import WhatsAppLog

    user = booking.user
    if not getattr(user, 'whatsapp_opt_in', True):
        return

    result = send_template(
        to_mobile=user.mobile,
        template_name=settings.WHATSAPP_TEMPLATE_NO_SHOW,
        params=[
            user.first_name or user.username,
            booking.provider_name,
            booking.hospital.name,
            str(booking.date),
            booking.token,
        ],
    )
    WhatsAppLog.objects.create(
        booking=booking,
        event_type='booking_no_show',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def send_doctor_payout_paid(batch):
    """Tell the doctor on WhatsApp that their pending balance has been paid out.

    batch: a PayoutBatch that has just been marked PROCESSED by
    payments.views.MarkPayoutPaidView. Doctors have no TokenWalla login (the
    Doctor model carries a `mobile`, not a User), so WhatsApp is the ONLY channel
    that reaches them — there is no push token to send to.

    Goes to doctor.mobile, so no patient `whatsapp_opt_in` gate applies.

    Template body (see notifications/WHATSAPP_TEMPLATES.md) params:
      {{1}} doctor name  {{2}} amount  {{3}} hospital name  {{4}} reference
    """
    from .models import WhatsAppLog

    doctor = batch.doctor
    if doctor is None:
        # A scan-centre payout. The centre is told by push instead: this
        # template's params are doctor-shaped ({{3}} is the hospital name) and
        # Meta approves templates by exact body, so reusing it here would send
        # an approved template with meaningless params.
        logger.info('[notifications] batch %s is a centre payout — no doctor WhatsApp', batch.id)
        return
    if not doctor.mobile:
        logger.info('[notifications] doctor %s has no mobile — skipping payout WhatsApp', doctor.id)
        return

    # Meta rejects blank template params, so an absent UTR needs a placeholder.
    reference = (batch.razorpay_payout_id or '').strip() or 'NA'

    result = send_template(
        to_mobile=doctor.mobile,
        template_name=settings.WHATSAPP_TEMPLATE_DOCTOR_PAYOUT,
        params=[
            doctor.name,
            f'{batch.total_amount:.2f}',
            doctor.hospital.name,
            reference,
        ],
    )
    WhatsAppLog.objects.create(
        booking=None,
        event_type='doctor_payout',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def send_centre_payout_paid(batch):
    """Tell a scanning or blood centre on WhatsApp that its balance was paid.

    batch: a PayoutBatch with `center` set, just marked PROCESSED by
    payments.views.MarkPayoutPaidView. Until this template existed the centre
    half of that view was push-only — `send_doctor_payout_paid` bails out on a
    centre batch because its body names a doctor AND their hospital, and Meta
    approves a template by its exact wording, so reusing it would have sent an
    approved template with meaningless params.

    A centre is its own business, so there is no third party to name: three
    params against the doctor template's four.

    Goes to the centre's own number, so no patient opt-in gate applies.

    Template body (see notifications/WHATSAPP_TEMPLATES.md §12) params:
      {{1}} centre name  {{2}} amount  {{3}} reference
    """
    from .models import WhatsAppLog

    centre = batch.center
    if centre is None:
        logger.info('[notifications] batch %s is a doctor payout — not a centre WhatsApp', batch.id)
        return
    if not centre.mobile:
        logger.info('[notifications] centre %s has no mobile — skipping payout WhatsApp', centre.id)
        return

    # Meta rejects blank template params, so an absent UTR needs a placeholder.
    reference = (batch.razorpay_payout_id or '').strip() or 'NA'

    result = send_template(
        to_mobile=centre.mobile,
        template_name=settings.WHATSAPP_TEMPLATE_CENTRE_PAYOUT,
        params=[
            centre.name,
            f'{batch.total_amount:.2f}',
            reference,
        ],
    )
    WhatsAppLog.objects.create(
        booking=None,
        event_type='centre_payout',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def send_staff_incentive_paid(hospital, amount, count, utr, staff=None):
    """Tell a hospital's staff-incentive payee their incentive was paid.

    Called by payments.views.MarkIncentivesPaidView once the rows are stamped.
    Goes to `Hospital.incentive_phone`; blank means the hospital never gave a
    number, so nothing is sent. It is the payee's own operational message, so no
    patient opt-in applies.

    Template body (see notifications/WHATSAPP_TEMPLATES.md §18) params:
      {{1}} staff name  {{2}} amount  {{3}} bookings  {{4}} hospital  {{5}} reference
    """
    from .models import WhatsAppLog

    # `staff` (ROADMAP 69) is an extra desk person; None = the hospital's main payee.
    payee_phone = staff.phone if staff else hospital.incentive_phone
    payee_name = staff.name if staff else hospital.incentive_name
    if not payee_phone:
        return

    result = send_template(
        to_mobile=payee_phone,
        template_name=settings.WHATSAPP_TEMPLATE_STAFF_INCENTIVE,
        params=[
            # Meta rejects blank params, so an unnamed payee needs a placeholder.
            (payee_name or '').strip() or 'Team',
            f'{amount:.2f}',
            str(count),
            hospital.name,
            (utr or '').strip() or 'NA',
        ],
    )
    WhatsAppLog.objects.create(
        booking=None,
        event_type='staff_incentive_paid',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def send_staff_weekly_summary(hospital, staff, amount, count, start, end):
    """Monday message: what one desk person earned last Mon-Sun (ROADMAP 71b).

    Called by run_daily_payouts. Does nothing while
    WHATSAPP_TEMPLATE_STAFF_WEEKLY is blank or the person has no phone.
    Template (notifications/WHATSAPP_TEMPLATES.md §22) params:
      {{1}} name  {{2}} amount  {{3}} bookings  {{4}} hospital  {{5}} date range
    """
    from .models import WhatsAppLog

    template = settings.WHATSAPP_TEMPLATE_STAFF_WEEKLY
    phone = staff.phone if staff else hospital.incentive_phone
    name = staff.name if staff else hospital.incentive_name
    if not template or not phone:
        return

    result = send_template(
        to_mobile=phone,
        template_name=template,
        params=[
            (name or '').strip() or 'Team',
            f'{amount:.2f}',
            str(count),
            hospital.name,
            f'{start:%d %b} to {end:%d %b}',
        ],
    )
    WhatsAppLog.objects.create(
        booking=None,
        event_type='staff_incentive_weekly',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def send_appointment_prep(booking):
    """Send the centre's own preparation instructions to the patient.

    `Scan.prep_instructions` has been captured, stored and serialised since
    scanning centres shipped, and has never reached a patient on any channel.
    For a blood centre that is the message that matters most: somebody who eats
    breakfast before a fasting panel loses the slot, the sample and the trip.

    Sent at BOOKING time rather than with the ~2h reminder on purpose — "fast
    for 8 hours" is useless two hours out. The cost is that a booking made three
    weeks ahead gets its prep three weeks ahead; a day-before pass would be the
    fix, and it needs a second cron window rather than a second template.

    No-ops when the provider left prep blank, which is most consultations and
    plenty of scans — an empty param would be rejected by Meta anyway.

    Template body (see notifications/WHATSAPP_TEMPLATES.md §14) params:
      {{1}} patient  {{2}} service  {{3}} centre  {{4}} date
      {{5}} prep instructions  {{6}} booking reference
    """
    from .models import WhatsAppLog

    if not booking.is_scan:
        return

    prep = one_line(getattr(booking.scan, 'prep_instructions', '') or '')
    if not prep:
        return

    user = booking.user
    if not getattr(user, 'whatsapp_opt_in', True):
        return

    patient_name = user.first_name or user.username
    result = send_template(
        to_mobile=user.mobile,
        template_name=settings.WHATSAPP_TEMPLATE_APPOINTMENT_PREP,
        params=[
            patient_name,
            booking.provider_name,
            booking.hospital.name,
            str(booking.date),
            prep,
            booking.token,
        ],
    )
    WhatsAppLog.objects.create(
        booking=booking,
        event_type='appointment_prep',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def send_queue_advance(booking):
    """Tell the patient on WhatsApp that they are next in the queue.

    The one notification where lateness makes it worthless: the patient has to
    physically walk in now. Push already covers this, but a push is only seen if
    the app is installed and its token is live — WhatsApp reaches the patient who
    booked from the website or never installed the app at all.

    Template body (see notifications/WHATSAPP_TEMPLATES.md) params:
      {{1}} patient name  {{2}} doctor  {{3}} hospital  {{4}} token
    """
    from .models import WhatsAppLog

    # ROADMAP 104: "you're next" is part of the paid live queue. With
    # LIVE_QUEUE_PAID on, a token that has not paid for it is not messaged.
    if settings.LIVE_QUEUE_PAID and not booking.queue_access:
        return

    user = booking.user
    if not getattr(user, 'whatsapp_opt_in', True):
        return

    result = send_template(
        to_mobile=user.mobile,
        template_name=settings.WHATSAPP_TEMPLATE_QUEUE_ADVANCE,
        params=[
            user.first_name or user.username,
            booking.provider_name,
            booking.hospital.name,
            booking.token,
        ],
    )
    WhatsAppLog.objects.create(
        booking=booking,
        event_type='queue_advance',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def send_booking_on_hold(booking):
    """Tell the patient the queue moved past them and they were put on hold.

    Without this the queue visibly advances past the patient with no explanation
    — the most common reason someone walks out believing they were forgotten.
    The message therefore has to say they are still in the queue, not dropped.

    Template body (see notifications/WHATSAPP_TEMPLATES.md) params:
      {{1}} patient name  {{2}} doctor  {{3}} hospital  {{4}} token
    """
    from .models import WhatsAppLog

    user = booking.user
    if not getattr(user, 'whatsapp_opt_in', True):
        return

    result = send_template(
        to_mobile=user.mobile,
        template_name=settings.WHATSAPP_TEMPLATE_ON_HOLD,
        params=[
            user.first_name or user.username,
            booking.provider_name,
            booking.hospital.name,
            booking.token,
        ],
    )
    WhatsAppLog.objects.create(
        booking=booking,
        event_type='booking_on_hold',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def send_hospital_cancellation(booking):
    """Tell the hospital a patient cancelled, so the slot can be reused.

    Goes to the hospital's own number, NOT the patient, so it is never gated on
    the patient's whatsapp_opt_in — mirroring send_hospital_new_booking. This is
    the other half of that message: the hospital is told when a booking arrives,
    so it should be told when one goes away.

    Template body (see notifications/WHATSAPP_TEMPLATES.md) params:
      {{1}} hospital name  {{2}} patient name  {{3}} doctor (or test)
      {{4}} date           {{5}} slot          {{6}} token

    A scan or lab booking gets the centre-worded body (§18): the doctor one
    reads "Patient X with Complete Blood Count". Branched on the BOOKING, the
    same as send_hospital_new_booking, for the same reason.
    """
    from .models import WhatsAppLog

    hospital = booking.hospital
    if not hospital.mobile:
        return

    template = (settings.WHATSAPP_TEMPLATE_CENTRE_CANCELLED if booking.is_scan
                else settings.WHATSAPP_TEMPLATE_HOSPITAL_CANCELLED)
    result = send_template(
        to_mobile=hospital.mobile,
        template_name=template,
        params=[
            hospital.name,
            booking.patient_display_name,
            booking.provider_name,
            str(booking.date),
            booking.slot,
            booking.token,
        ],
    )
    WhatsAppLog.objects.create(
        booking=booking,
        event_type='centre_cancellation' if booking.is_scan else 'hospital_cancellation',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def send_scan_report_ready(booking):
    """Tell a patient their scan report is available.

    Deliberately carries NO link. The report is medical PII served only behind
    an ownership check, and a WhatsApp message is forwardable — putting a URL in
    it would hand the report to whoever the message reaches. The patient opens
    the app or the site, where their session proves who they are.

    Params: {{1}} patient {{2}} scan {{3}} centre {{4}} booking reference.
    "Booking reference", never "token" — the word token beside a code-like value
    trips Meta's Authentication/OTP classifier and gets the template rejected
    (see WHATSAPP_TEMPLATES.md §2).

    Goes to the ACCOUNT HOLDER, like every other patient message — never the
    beneficiary's `booked_for_mobile`. The body says "open TokenWalla to view
    it", and only the account that booked can open the report; and that
    number is whatever the booker typed at checkout, unverified, so sending
    there let any patient point a report notice at any phone.
    """
    from .models import WhatsAppLog

    user = booking.user
    if not getattr(user, 'whatsapp_opt_in', True):
        return

    result = send_template(
        to_mobile=user.mobile,
        template_name=settings.WHATSAPP_TEMPLATE_SCAN_REPORT,
        params=[
            user.first_name or user.username,
            booking.provider_name,
            booking.hospital.name,
            booking.token,
        ],
    )
    WhatsAppLog.objects.create(
        booking=booking,
        event_type='scan_report_ready',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def send_pass_expiring(appointment_pass):
    """Tell a patient their Appointment Pass visits lapse in ~3 days.

    Not a fallback the caller picks between: `push_pass_expiring` reaches
    nobody who hasn't installed the app, and every pass sold today is bought on
    the web, so for a real buyer this is the only channel that arrives at all
    (ROADMAP 14c). Both fire; each already declines on its own terms — push on
    having no registered device, this on `whatsapp_opt_in`.

    Params: {{1}} patient  {{2}} whole days until it lapses  {{3}} visits left.
    That is the APPROVED body, read off WhatsApp Manager 2026-10-10: "Hi {{1}},
    your TokenWalla Appointment Pass expires in {{2}} days. You still have {{3}}
    visit(s) remaining." The body first drafted in WHATSAPP_TEMPLATES.md §15
    took "2 free visits" and a date, which is what this sent — rendering
    "expires in 2 free visits days. You still have 12 Oct 2026 visit(s)".
    Meta renders what it approved, so the params follow the approved body.

    The template is APPROVED (2026-09-09, WHATSAPP_TEMPLATES.md section 15), so
    a `failed` row here is a real delivery failure to investigate, not the
    expected unapproved state — ROADMAP 14c is waiting on the first `sent` one.
    """
    from .models import WhatsAppLog

    user = appointment_pass.user
    if not getattr(user, 'whatsapp_opt_in', True):
        return

    # Rounded UP, never 0: the cron fires on the first run inside the 3-day
    # window (~2.99 days left), which should read "3 days", not "2".
    seconds_left = (appointment_pass.expires_at - timezone.now()).total_seconds()
    days_left = max(1, math.ceil(seconds_left / 86400))
    result = send_template(
        to_mobile=user.mobile,
        template_name=settings.WHATSAPP_TEMPLATE_PASS_EXPIRING,
        params=[
            user.first_name or user.username,
            str(days_left),
            str(appointment_pass.remaining),
        ],
    )
    # No booking to point at — a pass outlives the booking that bought it, the
    # same reason the payout notification leaves this null.
    WhatsAppLog.objects.create(
        event_type='pass_expiring',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def send_doctor_delay_alert(booking, delay_minutes, updated_time, escalated=False):
    """Tell the patient their doctor is running late and give the new time.

    Template body (see notifications/WHATSAPP_TEMPLATES.md) params:
      {{1}} patient name  {{2}} doctor name  {{3}} delay in minutes  {{4}} updated time

    Idempotency guard: a receptionist can re-send the same delay more than once
    in a few minutes, and each click fires this per affected booking — so skip
    if this booking already got a delay alert in the last 15 minutes, sent or
    failed, rather than re-texting the patient every time.

    `escalated=True` bypasses the guard, and the caller
    (doctors.views.set_delay) sets it when the delay GREW. A bigger number is
    new information the patient has to have: suppressing 30 → 60 leaves them
    believing 30 and arriving half an hour early, which is worse than a second
    text. Note the default is False, so a caller that doesn't know the previous
    value keeps the old behaviour.

    ponytail: any growth re-sends, so 10 → 15 → 20 now costs three texts where
    it used to cost one. Add a minimum-growth threshold here if receptionists
    report the noise; don't add it on a guess.
    """
    from .models import WhatsAppLog

    user = booking.user
    if not getattr(user, 'whatsapp_opt_in', True):
        return

    window_start = timezone.now() - timedelta(minutes=15)
    if not escalated and WhatsAppLog.objects.filter(
        booking=booking, event_type='doctor_delay', created__gte=window_start,
    ).exists():
        return

    patient_name = user.first_name or user.username
    result = send_template(
        to_mobile=user.mobile,
        template_name=settings.WHATSAPP_TEMPLATE_DOCTOR_DELAY,
        params=[
            patient_name,
            booking.provider_name,
            str(delay_minutes),
            updated_time,
        ],
    )
    WhatsAppLog.objects.create(
        booking=booking,
        event_type='doctor_delay',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def send_payment_refunded(user, text):
    """Tell a patient their payment was refunded (or will be) when the phone
    that paid is not the one being answered: the Razorpay webhook or the admin
    Book button refunded it. Does nothing while WHATSAPP_TEMPLATE_PAYMENT_REFUND
    is blank (not approved yet) or the patient opted out.
    Template (notifications/WHATSAPP_TEMPLATES.md §23) params:
      {{1}} patient name  {{2}} what happened and the refund, one line
    """
    from .models import WhatsAppLog

    template = settings.WHATSAPP_TEMPLATE_PAYMENT_REFUND
    if not template or not getattr(user, 'whatsapp_opt_in', True) or not user.mobile:
        return
    result = send_template(
        to_mobile=user.mobile,
        template_name=template,
        params=[user.first_name or user.username, one_line(text, 400)],
    )
    WhatsAppLog.objects.create(
        booking=None,
        event_type='payment_refunded',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def _paid_to(influencer):
    """Where the money went, for the influencer's paid message. UPI first, as
    the admin Payouts row lists it; else the last 4 of the account number found
    in the free-text bank details (9+ digits, so an IFSC's digits never match)."""
    if influencer.upi_id.strip():
        return f'UPI {influencer.upi_id.strip()}'
    runs = re.findall(r'\d{9,18}', influencer.bank_details or '')
    if runs:
        return f'bank account ending {max(runs, key=len)[-4:]}'
    return 'your bank account'


def send_influencer_paid(influencer, amount, visits, utr):
    """Tell an influencer their commission was paid (ROADMAP 81).

    Called by influencers.views.AdminMarkPaidView after the rows are stamped.
    It is their own money, so it goes whatever their patient opt-in says.
    Template (notifications/WHATSAPP_TEMPLATES.md §24) params:
      {{1}} name  {{2}} amount  {{3}} visits  {{4}} code  {{5}} paid to  {{6}} reference
    """
    from .models import WhatsAppLog

    user = influencer.user
    if not user.mobile:
        return
    result = send_template(
        to_mobile=user.mobile,
        template_name=settings.WHATSAPP_TEMPLATE_INFLUENCER_PAYOUT,
        params=[
            # Meta rejects blank params.
            (user.first_name or '').strip() or 'there',
            f'{amount:.2f}',
            str(visits),
            influencer.code,
            _paid_to(influencer),
            (utr or '').strip() or 'NA',
        ],
    )
    WhatsAppLog.objects.create(
        booking=None,
        event_type='influencer_payout',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )


def send_hospital_approved(hospital):
    """Tell a hospital its sign-up was approved and it can log in (ROADMAP 94).

    Called by hospitals.views.HospitalApproveView after the status is saved.
    Goes to the hospital's login mobile, its own account, so no patient opt-in
    applies. Nothing is sent while WHATSAPP_TEMPLATE_HOSPITAL_APPROVED is blank.
    Template (notifications/WHATSAPP_TEMPLATES.md §25) params: {{1}} hospital name
    """
    from .models import WhatsAppLog

    template = settings.WHATSAPP_TEMPLATE_HOSPITAL_APPROVED
    if not template or not hospital.mobile:
        return
    result = send_template(
        to_mobile=hospital.mobile,
        template_name=template,
        params=[hospital.name.strip() or 'there'],   # Meta rejects blank params
    )
    WhatsAppLog.objects.create(
        booking=None,
        event_type='hospital_approved',
        status='sent' if result['success'] else 'failed',
        wa_message_id=result.get('message_id') or '',
        error=result.get('error') or '',
    )
