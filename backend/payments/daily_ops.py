"""
backend/payments/daily_ops.py

The daily operations summary — the one screen Vishnu checks before deciding how
to spend the day.

Doctor payouts are MANUAL by design (see CLAUDE.md): Razorpay settles to
TokenWalla, Vishnu wires each doctor from the Slice current account, then marks
it paid in the admin. A human sits in the money path on purpose, so the job of
this module is to make that human's daily check fast and complete — not to
replace it.

Everything here is READ-ONLY. No money moves, no rows are written. It is safe to
call as often as you like.

Kept out of views.py so the numbers can be tested directly, without HTTP.
"""
import logging
from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, Min, Q, Sum
from django.utils import timezone

from bookings.models import Booking
from payments.models import DoctorLedger, Payment
from payments.payout_utils import choose_mode, payout_target

ZERO = Decimal('0.00')
logger = logging.getLogger(__name__)

# A completed booking should be ledgered by the next daily cron run. If rows are
# still PENDING well past that, the cron isn't running — which is silent, and is
# exactly the kind of thing a daily check exists to catch.
LEDGER_LAG_DAYS = 2

# How long an unpaid ledger row can sit before it's worth nagging about. This is
# a prompt for Vishnu to wire money, never a prompt to automate the wire.
PAYOUT_AGEING_DAYS = 3


def _money(value):
    """Decimal → the 2dp string the API returns. None/0 both become '0.00'."""
    return str((value or ZERO).quantize(Decimal('0.01')))


def _booking_counts(day):
    """Today's bookings, counted by status in a single query."""
    counts = Booking.objects.filter(date=day).aggregate(
        total=Count('id'),
        confirmed=Count('id', filter=Q(status=Booking.CONFIRMED)),
        in_progress=Count('id', filter=Q(status=Booking.IN_PROGRESS)),
        on_hold=Count('id', filter=Q(status=Booking.ON_HOLD)),
        completed=Count('id', filter=Q(status=Booking.COMPLETED)),
        cancelled=Count('id', filter=Q(status=Booking.CANCELLED)),
        no_show=Count('id', filter=Q(status=Booking.NO_SHOW)),
    )
    return {k: v or 0 for k, v in counts.items()}


def _collected(day):
    """What actually landed in the Razorpay account today.

    Split the way the money is actually owed onward, because "revenue" and
    "money in the account" are not the same number and confusing them is how a
    payout goes wrong:

      doctor_fees  — collected online, owed to doctors. NOT ours.
      gst          — owed to the government. NOT ours.
      platform+gateway — TokenWalla's actual revenue.

    `offline_doctor_fees` never touches us at all: in SERVICE_ONLY mode the
    patient settles the consultation fee at the clinic. It's reported so the
    day's totals reconcile against what hospitals see.
    """
    agg = Payment.objects.filter(
        status=Payment.PAID, created__date=day,
    ).aggregate(
        count=Count('id'),
        gross=Sum('final_amount'),
        doctor_fees=Sum('doctor_fee'),
        offline_doctor_fees=Sum('offline_doctor_fee'),
        platform_fee=Sum('platform_fee'),
        gateway_fee=Sum('gateway_fee'),
        gst=Sum('gst_amount'),
    )
    platform = agg['platform_fee'] or ZERO
    gateway = agg['gateway_fee'] or ZERO
    return {
        'payments': agg['count'] or 0,
        'gross': _money(agg['gross']),
        'doctor_fees': _money(agg['doctor_fees']),
        'offline_doctor_fees': _money(agg['offline_doctor_fees']),
        'platform_fee': _money(platform),
        'gateway_fee': _money(gateway),
        'gst': _money(agg['gst']),
        # What TokenWalla actually keeps: the service fee, GST excluded.
        'tokenwalla_revenue': _money(platform + gateway),
    }


def _outstanding_by_doctor():
    """Net unbatched ledger balance per payee:
    [((doctor_id, center_id), net_amount), ...].

    Grouped on BOTH columns, not just doctor_id: exactly one of them is set on
    any row, so grouping on doctor_id alone would fold every scanning centre in
    the country into a single `None` bucket — one balance where there should be
    one per centre, and an owed-count that is wrong the moment a second centre
    is owed anything.

    Includes non-positive balances, which the payouts page deliberately hides —
    a provider whose absence clawbacks exceed their earnings is owed nothing,
    but it's worth seeing on the daily check rather than never.
    """
    rows = (
        DoctorLedger.objects
        .filter(payout_batch__isnull=True)
        .order_by()                       # clear Meta.ordering — it breaks GROUP BY
        .values('doctor_id', 'center_id')
        .annotate(net=Sum('amount'))
    )
    return [((r['doctor_id'], r['center_id']), r['net'] or ZERO) for r in rows]


def _payouts_owed(balances):
    """Total currently owed to providers, and how many are waiting."""
    payable = [amount for _, amount in balances if amount > 0]
    return {
        'doctors_owed': len(payable),
        'total_owed': _money(sum(payable, ZERO)),
    }


def _attention(day, balances):
    """Things that need a human. Ordered worst-first; empty list means clear.

    Each item is {code, severity, message, count} — severity is 'high' for
    anything touching money or a patient, 'medium' for everything else.
    """
    items = []
    now = timezone.now()

    # 0. Refunds promised to patients that Razorpay refused (ROADMAP: refunds
    #    owed). Every one is a patient out of pocket with nobody else tracking it.
    from payments.models import PaymentClaim
    owed = PaymentClaim.objects.filter(
        kind=PaymentClaim.REFUND, razorpay_refund_id='', amount__gt=0)
    agg = owed.aggregate(n=Count('id'), total=Sum('amount'), oldest=Min('created'))
    if agg['n']:
        oldest = timezone.localtime(agg['oldest']).strftime('%d %b')
        items.append({
            'code': 'refunds_owed',
            'severity': 'high',
            'count': agg['n'],
            'message': (
                f"{agg['n']} patient refund(s), \u20b9{_money(agg['total'])} in all, failed at "
                f'Razorpay and were promised within 24 hours (oldest {oldest}). Refund each '
                f'in the Razorpay dashboard, then press Mark refunded on the Paid, no token page.'
            ),
        })

    # 1. The ledger cron has stopped. Silent failure: bookings complete, doctors
    #    simply never appear on the payouts page.
    lag_cutoff = day - timedelta(days=LEDGER_LAG_DAYS)
    # Same status set the cron settles (COMPLETED + NO_SHOW). If this probe
    # watched only COMPLETED, a NO_SHOW payout that never got ledgered would be
    # invisible on the one screen checked every day.
    stuck_ledger = Booking.objects.filter(
        status__in=(Booking.COMPLETED, Booking.NO_SHOW),
        doctor_payout_status=Booking.PAYOUT_PENDING,
        date__lt=lag_cutoff,
    ).count()
    if stuck_ledger:
        items.append({
            'code': 'ledger_not_running',
            'severity': 'high',
            'count': stuck_ledger,
            'message': (
                f'{stuck_ledger} completed booking(s) older than {LEDGER_LAG_DAYS} '
                f'days still have no ledger row. run_daily_payouts may not be '
                f'running — check the Railway cron service.'
            ),
        })

    # 1b. The staff-reward step of the same run (ROADMAP 85d). Separate from 1:
    #     it can fail on its own, and most bookings owe a doctor nothing, so 1
    #     can stay quiet while staff rewards pile up unrecorded.
    from payments.incentive_utils import missed_run
    missed, oldest = missed_run(day)
    if missed:
        items.append({
            'code': 'staff_rewards_not_recorded',
            'severity': 'high',
            'count': missed,
            'message': (
                f'{missed} staff reward(s) from {oldest:%d %b} or earlier are still not '
                f'recorded, so nobody can be paid for them. run_daily_payouts may not be '
                f'running — check the payouts.cron service on Railway.'
            ),
        })

    # 2. Doctors who have been waiting on a manual wire too long.
    ageing_cutoff = now - timedelta(days=PAYOUT_AGEING_DAYS)
    ageing = (
        DoctorLedger.objects
        .filter(payout_batch__isnull=True, amount__gt=0, created_at__lt=ageing_cutoff)
        .order_by()
        .values('doctor_id', 'center_id')
        .distinct()
        .count()
    )
    if ageing:
        items.append({
            'code': 'payouts_ageing',
            'severity': 'high',
            'count': ageing,
            'message': (
                f'{ageing} provider(s) have money owed for more than '
                f'{PAYOUT_AGEING_DAYS} days. Wire from the Slice account, then '
                f'mark paid on the payouts page.'
            ),
        })

    # 3. Owed money with nowhere to send it — invisible until you try to pay.
    owed_doctor_ids = [d for (d, _c), amount in balances if amount > 0 and d]
    owed_center_ids = [c for (_d, c), amount in balances if amount > 0 and c]
    missing = 0
    if owed_doctor_ids:
        from doctors.models import Doctor
        for doctor in Doctor.objects.select_related('hospital').filter(pk__in=owed_doctor_ids):
            if choose_mode(payout_target(doctor)) is None:
                missing += 1
    if owed_center_ids:
        # A centre is its own payout target — the same Hospital payout fields.
        from hospitals.models import Hospital
        for center in Hospital.objects.filter(pk__in=owed_center_ids):
            if choose_mode(center) is None:
                missing += 1
    if missing:
        items.append({
            'code': 'no_payout_details',
            'severity': 'high',
            'count': missing,
            'message': (
                f'{missing} provider(s) are owed money but have no UPI or bank '
                f'details on file. You cannot pay them until this is fixed.'
            ),
        })

    # 4. A queue someone forgot to close. The patient's booking is stranded in a
    #    live state and will never complete on its own.
    stale_queue = Booking.objects.filter(
        status__in=[Booking.IN_PROGRESS, Booking.ON_HOLD], date__lt=day,
    ).count()
    if stale_queue:
        items.append({
            'code': 'stale_queue',
            'severity': 'medium',
            'count': stale_queue,
            'message': (
                f'{stale_queue} booking(s) from before today are still '
                f'In Progress or On Hold. A hospital left the queue open.'
            ),
        })

    # 4a. The reminders cron has stopped. It also runs mark_daily_no_shows, so
    #     CONFIRMED bookings from finished days pile up. Cutoff is an hour past
    #     midnight so the first hour of the day never false-alarms.
    from bookings.utils import unswept_no_show_bookings
    unswept = unswept_no_show_bookings(timezone.localdate(now - timedelta(hours=1))).count()
    if unswept:
        items.append({
            'code': 'reminders_not_running',
            'severity': 'high',
            'count': unswept,
            'message': (
                f'{unswept} booking(s) from earlier days are still Confirmed. The '
                f'send_appointment_reminders cron on Railway may have stopped, so '
                f'patients are not getting reminders either. Check that service\'s '
                f'latest run.'
            ),
        })

    # 4a2. WhatsApp failing for everyone (expired Meta token, wrong template name).
    from notifications.models import WhatsAppLog
    wa = WhatsAppLog.objects.filter(created__gte=now - timedelta(hours=24)).aggregate(
        total=Count('id'), failed=Count('id', filter=Q(status='failed')))
    if wa['failed'] >= 3 and wa['failed'] * 2 >= wa['total']:
        last = WhatsAppLog.objects.filter(
            status='failed', created__gte=now - timedelta(hours=24)
        ).order_by('-created', '-id').values_list('error', flat=True).first() or ''
        last = ' '.join(last.split())[:120]
        items.append({
            'code': 'whatsapp_failing',
            'severity': 'high',
            'count': wa['failed'],
            'message': (
                f"{wa['failed']} of {wa['total']} WhatsApp messages in the last 24 hours "
                f'failed. Latest error: {last}. Patients may not be getting their '
                f'tokens. Check the WhatsApp token and template names on Railway.'
            ),
        })

    # 4b. Sign-ups waiting on approval (ROADMAP 94). The hospital can't log in
    #     until someone approves it, and nothing else tells admin it's there.
    from hospitals.models import Hospital, exclude_test_hospitals
    waiting = exclude_test_hospitals(Hospital.objects.filter(status='pending'))
    n_waiting = waiting.count()
    if n_waiting:
        oldest = timezone.localtime(waiting.order_by('created').first().created)
        items.append({
            'code': 'hospitals_waiting',
            'severity': 'medium',
            'count': n_waiting,
            'message': (
                f'{n_waiting} hospital sign-up(s) are waiting for approval, the oldest '
                f'since {oldest:%d %b}. Approve or reject them on the Hospitals page.'
            ),
        })

    # 5. Net-negative balances: clawbacks currently exceed earnings, so the
    #    payouts page shows nothing for this doctor. Worth knowing about.
    negative = sum(1 for _, amount in balances if amount < 0)
    if negative:
        items.append({
            'code': 'negative_balance',
            'severity': 'medium',
            'count': negative,
            'message': (
                f'{negative} doctor(s) have a negative ledger balance — absence '
                f'clawbacks exceed earnings, so nothing is owed to them yet.'
            ),
        })

    return items


# More than half the people who tried to pay this week never got through.
DROPOFF_DAYS = 7
DROPOFF_MIN_PEOPLE = 5


def _checkout_dropoffs(now):
    """The alarm for a checkout that stopped working (ROADMAP 97). Razorpay's
    phone Checkout once opened on one pre-picked UPI app that wasn't installed,
    and Pay hung until it timed out. The fix leans on undocumented Razorpay
    behaviour, so nothing else would notice if it came back. Asks Razorpay,
    because a failed attempt never reaches our database. None when it's quiet
    or Razorpay can't be reached: the rest of the page must still load."""
    from payments.razorpay_utils import checkout_dropoffs
    try:
        tried, never = checkout_dropoffs((now - timedelta(days=DROPOFF_DAYS)).timestamp())
    except Exception as exc:
        logger.warning('Daily Ops: checkout drop-off check failed: %s', exc)
        return None
    if tried < DROPOFF_MIN_PEOPLE or never * 2 <= tried:
        return None
    return {
        'code': 'checkout_dropoffs',
        'severity': 'high',
        'count': never,
        'message': (
            f'{never} of {tried} people who tried to pay in the last {DROPOFF_DAYS} '
            f'days never got through. Open Pay & Book on a phone and check that '
            f'tapping a UPI app opens it.'
        ),
    }


def build_daily_summary(day=None, gateway=False):
    """The whole daily check as one dict. Read-only; safe to call repeatedly."""
    day = day or timezone.localdate()
    balances = _outstanding_by_doctor()
    attention = _attention(day, balances)
    if gateway:   # the admin page asks; tests and scripts stay offline
        dropoffs = _checkout_dropoffs(timezone.now())
        if dropoffs:
            attention.insert(0, dropoffs)

    return {
        'date': str(day),
        'bookings': _booking_counts(day),
        'collected': _collected(day),
        'payouts': _payouts_owed(balances),
        'attention': attention,
        # One glance: is anything wrong at all?
        'all_clear': not attention,
    }
