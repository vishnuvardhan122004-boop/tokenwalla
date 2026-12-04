"""
Daily doctor-ledger run. Wire to Railway cron, scheduled once a day, next-day —
after Razorpay's settlement to our account has landed:

    python manage.py run_daily_payouts

Steps (see the feature spec §6):
  1. Find COMPLETED, not-yet-paid, not-refunded bookings with a fee split.
  2. Write one DoctorLedger row each: BOOKING_COMPLETED (+doctor_fee), keyed to
     the doctor or — for a scan booking — to the scanning centre. Nothing is
     deducted; the provider receives the whole online fee. Move the booking to
     PROCESSING.
  3. CANCELLED bookings whose provider fee was collected online: ledger the
     part the patient's refund tier did NOT return (CANCELLATION_RETAINED).
     Decided 2026-10-10 (ROADMAP 35): that money is the provider's, which is
     what the hospital's payment summary already showed them as owed.

  4. Staff incentive (ROADMAP 60): one StaffIncentive row per paid, COMPLETED,
     unrefunded booking whose hospital has a payee UPI — STAFF_INCENTIVE (₹7) with
     STAFF_INCENTIVE_ENABLED on when it was completed, ₹0 if it was off. A separate table, never the
     doctor ledger. See _ledger_staff_incentives.
  5. Influencer commissions (ROADMAP 81). 6. The hospital's ₹5 of each paid live-queue
     unlock (ROADMAP 104): one DoctorLedger row to the hospital, or held / dropped.

Payouts themselves are MANUAL from here — the admin payouts page
(payments.views.PendingPayoutsView / MarkPayoutPaidView) aggregates every
doctor's unbatched ledger rows live and lets staff mark a doctor paid once
they've actually wired the money. There is no automated gateway payout step.

Idempotent: the PENDING filter stops this re-processing a booking twice.
"""
import logging
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Case, DecimalField, Q, Value, When
from django.db.models.functions import Coalesce
from django.utils import timezone

from decimal import Decimal, ROUND_HALF_UP

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital, HospitalStaff
from payments.incentive_utils import (EARNS_Q, STAFF_NAME_WINDOW_DAYS, current_rate,
                                      earned_incentives, name_cutoff)
from payments.models import DoctorLedger, LiveQueuePurchase, Payment, StaffIncentive
from payments.payout_utils import choose_mode, ledger_owner
# Housekeeping passengers at the end of run(); see the notes there.
from users.models import RateCounter

logger = logging.getLogger('tokenwalla')


def _ledger_once(booking, amount, reason, owner) -> bool:
    """Write ONE ledger row for `booking` and move it to PROCESSING.

    Re-fetches under a row lock and re-checks the payout status: the
    idempotency guard against a second concurrent run double-ledgering (and so
    double-paying) the same booking. The loser sees PROCESSING/PAID and skips.
    Shared by every kind of row this command writes, so there is one copy of it.
    """
    with transaction.atomic():
        locked = Booking.objects.select_for_update().get(pk=booking.pk)
        if locked.doctor_payout_status != Booking.PAYOUT_PENDING:
            return False
        DoctorLedger.objects.create(booking=locked, amount=amount, reason=reason, **owner)
        locked.doctor_payout_status = Booking.PAYOUT_PROCESSING
        locked.save(update_fields=['doctor_payout_status'])
    return True


class Command(BaseCommand):
    help = "Write doctor-ledger entries for newly completed bookings."

    def handle(self, *args, **options):
        eligible = (
            Booking.objects
            # NO_SHOW is included deliberately. On a FULL-mode provider the
            # consultation fee (or scan price) was collected online, and a
            # patient no-show is documented as terminal and NON-refundable — so
            # without this the money was collected on the provider's behalf,
            # never ledgered to them and never returned to the patient, and
            # TokenWalla simply kept it. That contradicts the money rule in
            # CLAUDE.md: our revenue is the service fee, the provider's payout
            # is the full online consultation fee.
            #
            # The slot was held and lost, which is the same reasoning
            # refunds.unused_pass_share already applies when it counts a NO_SHOW
            # sibling as consumed.
            .filter(status__in=(Booking.COMPLETED, Booking.NO_SHOW),
                    doctor_payout_status=Booking.PAYOUT_PENDING)
            .exclude(payment__refunds__isnull=False)   # never pay out a refunded booking
            .select_related('doctor', 'payment', 'scan__center')
        )

        written = 0
        for booking in eligible:
            payment = getattr(booking, 'payment', None)
            doctor_fee = payment.doctor_fee if payment else 0
            # Legacy bookings with no fee split collected no doctor fee → nothing
            # to pay out. Mark settled so we don't re-scan them.
            if not payment or doctor_fee <= 0:
                booking.doctor_payout_status = Booking.PAYOUT_PAID
                booking.save(update_fields=['doctor_payout_status'])
                continue

            # Doctor or scanning centre. Left PENDING (not settled) if neither
            # resolves, so the booking is re-scanned every run and surfaces as a
            # visible backlog rather than money owed quietly vanishing.
            owner = ledger_owner(booking)
            if owner is None:
                logger.error(
                    'Booking %s has no payout owner (no doctor, no scan centre). '
                    'Left PENDING on purpose.', booking.id)
                continue

            try:
                if _ledger_once(booking, doctor_fee, DoctorLedger.BOOKING_COMPLETED, owner):
                    written += 1
            except Exception as exc:
                logger.exception('Ledgering failed for booking %s: %s', booking.id, exc)

        written += self._ledger_cancellations()

        msg = f'Ledgered {written} booking(s). Payouts are manual — see the admin payouts page.'
        logger.info(msg)
        self.stdout.write(self.style.SUCCESS(msg))

        incentives = self._ledger_staff_incentives()
        self.stdout.write(f'Staff incentive rows written: {incentives}.')
        commissions = self._ledger_influencer_commissions()
        self.stdout.write(f'Influencer commission rows written: {commissions}.')
        live_queue = self._ledger_live_queue_shares()
        self.stdout.write(f'Live queue hospital shares recorded: {live_queue}.')
        if timezone.localdate().weekday() == 0:      # Monday
            self.stdout.write(f'Weekly staff summaries sent: {self._send_staff_weekly()}.')

        self._housekeeping()

    def _ledger_staff_incentives(self) -> int:
        """Step 4: one StaffIncentive row per booking we were paid a service fee for.

        Eligible = COMPLETED, a PAID Payment with platform_fee > 0, no Refund,
        dated on/after STAFF_INCENTIVE_FROM, at a hospital that has a payee UPI.
        `platform_fee > 0` is the rule that must never loosen: it is what keeps
        walk-ins, self check-ins (no Payment) and pass redemptions (fee waived)
        from ever earning anyone anything.

        The amount is the rate stamped at completion: the server constant if the
        flag was on then, ₹0 if it was off (the flag now, for a booking completed
        before the stamp existed). The ₹0 row still marks the booking handled,
        so switching the flag on later never pays for bookings completed while
        it was off.

        No UPI yet for whoever earned it: a booking that earned money gets no
        row and waits, picked up and paid once a UPI is entered (the staff
        member earned it; there was just nowhere to send it). A ₹0 one gets
        its ₹0 row like everyone else. Skipping them while off left them
        unhandled, so entering a UPI after the flag went on paid the full amount for
        bookings completed while it was off (decided with Vishnu 2026-11-08).
        `booking` is unique, so a rerun or a concurrent run cannot ledger a
        booking twice.
        """
        # The rate stamped when the booking was COMPLETED (Booking.incentive_rate),
        # so a flag flipped since then never re-prices it: off mid-day still pays
        # the visits finished while it was on, on mid-day pays nothing for the
        # ones finished while it was off. NULL (completed before the stamp
        # existed) falls back to the flag now, as before.
        money = DecimalField(max_digits=6, decimal_places=2)
        rate = Coalesce('incentive_rate', Value(current_rate()), output_field=money)
        named_only = settings.STAFF_NAMED_ONLY
        if named_only:
            # ROADMAP 85b: nobody named inside the window = held (excluded
            # below); nobody named after it = dropped, its ₹0 row marks it handled.
            rate = Case(When(completed_by_staff__isnull=True, date__lt=name_cutoff(),
                             then=Value(Decimal('0.00'))), default=rate, output_field=money)
        eligible = (
            Booking.objects
            .filter(EARNS_Q, status=Booking.COMPLETED, staff_incentive__isnull=True)
            .exclude(payment__refunds__isnull=False)
            .annotate(rate=rate)
            # No UPI for whoever earned it = held, not lost (ROADMAP 69): a
            # booking completed by a PIN-signed-in person needs THEIR UPI, one
            # with nobody picked needs the hospital's main payee UPI. Only money
            # is held; a ₹0 booking gets its ₹0 row whatever the UPI.
            .exclude(Q(rate__gt=0) & (
                Q(completed_by_staff__isnull=True, hospital__incentive_upi='')
                | Q(completed_by_staff__isnull=False, completed_by_staff__upi='')))
        )
        if named_only:
            eligible = eligible.exclude(rate__gt=0, completed_by_staff__isnull=True)
        written = 0
        for booking in eligible:
            try:
                with transaction.atomic():
                    # Re-check under the locks with the scan's own rules: a refund,
                    # a status change, a cleared UPI or a desk re-pick to someone
                    # with no UPI that landed since the scan above must win.
                    # Lock order: the booking (freezes who handled it), then the
                    # payee's row, then re-read. A UPI edit touches only the payee
                    # row, so without its lock a UPI cleared between the re-read
                    # and the write was still paid.
                    pick = (Booking.objects.select_for_update()
                            .filter(pk=booking.pk)
                            .values('completed_by_staff_id', 'hospital_id').first())
                    if pick is None:
                        continue
                    if pick['completed_by_staff_id']:
                        HospitalStaff.objects.select_for_update().filter(
                            pk=pick['completed_by_staff_id']).first()
                    else:
                        Hospital.objects.select_for_update().filter(
                            pk=pick['hospital_id']).first()
                    locked = eligible.filter(pk=booking.pk).first()
                    if locked is None:
                        continue
                    _, created = StaffIncentive.objects.get_or_create(
                        booking=locked,
                        defaults={'hospital_id': locked.hospital_id, 'amount': locked.rate,
                                  'staff_id': locked.completed_by_staff_id})
                written += created
            except Exception as exc:
                logger.exception('Staff incentive for booking %s failed: %s', booking.id, exc)
        return written

    def _ledger_live_queue_shares(self) -> int:
        """Step 6 (ROADMAP 104): the hospital's ₹5 of each paid ₹11 live-queue unlock.

        One DoctorLedger row per unlock (`LiveQueuePurchase.ledgered_at` is the
        guard, re-checked under the row lock), owed to the HOSPITAL (`center`),
        never a doctor or a staff member, and paid by hand through the same
        mark-paid flow. A hospital with no payout account is HELD, then DROPPED at
        ₹0 once the purchase is older than the staff-reward window
        (`name_cutoff()`, the STAFF_NAMED_ONLY hold-then-drop rule, not a second
        copy of it): the row is stamped handled but no ledger row is written.
        Runs whatever LIVE_QUEUE_PAID says: an unlock already paid is owed.
        """
        written = 0
        for pk in LiveQueuePurchase.objects.filter(ledgered_at__isnull=True).values_list('pk', flat=True):
            try:
                with transaction.atomic():
                    purchase = (LiveQueuePurchase.objects.select_for_update()
                                .select_related('booking').filter(pk=pk).first())
                    if purchase is None or purchase.ledgered_at:
                        continue
                    # The payee's row is locked too, so a payout account removed
                    # between the check and the write cannot still be credited.
                    hospital = Hospital.objects.select_for_update().get(pk=purchase.booking.hospital_id)
                    if choose_mode(hospital) is None:
                        if timezone.localtime(purchase.created).date() >= name_cutoff():
                            continue                       # held: nowhere to send it yet
                        purchase.ledgered_at = timezone.now()   # dropped at ₹0
                        purchase.save(update_fields=['ledgered_at'])
                        logger.warning('Live queue share for booking %s dropped: hospital %s '
                                       'had no payout account for %s days.',
                                       purchase.booking_id, hospital.id, STAFF_NAME_WINDOW_DAYS)
                        continue
                    entry = DoctorLedger.objects.create(
                        center=hospital, booking=purchase.booking,
                        amount=purchase.hospital_share, reason=DoctorLedger.LIVE_QUEUE_SHARE)
                    purchase.ledger_entry = entry
                    purchase.ledgered_at = timezone.now()
                    purchase.save(update_fields=['ledger_entry', 'ledgered_at'])
                    written += 1
            except Exception as exc:
                logger.exception('Live queue share for purchase %s failed: %s', pk, exc)
        return written

    def _ledger_influencer_commissions(self) -> int:
        """Step 5: ₹5 to the influencer for each completed visit booked with their code.

        Only a COMPLETED booking earns, so a cancelled, refunded or no-show one
        never does and nothing needs clawing back. Eligible = a PAID Payment
        that carries an influencer, no Refund. One row per booking (`booking` is
        unique) and at most INFLUENCER_CODE_USES (5) per patient per influencer,
        so extra discounted orders paid before any was booked earn nothing
        (at 1: one per patient, any influencer, the original rule). Runs whatever INFLUENCER_CODES_ENABLED says:
        a booking already discounted was promised its commission.
        """
        from influencers.models import InfluencerCommission
        from payments.fees import INFLUENCER_COMMISSION

        eligible = (Booking.objects
                    .filter(status=Booking.COMPLETED, payment__status=Payment.PAID,
                            payment__influencer__isnull=False,
                            influencer_commission__isnull=True)
                    .exclude(payment__refunds__isnull=False)
                    .select_related('payment')
                    .order_by('date', 'id'))
        written = 0
        for booking in eligible:
            try:
                with transaction.atomic():
                    locked = (Booking.objects.select_for_update()
                              .filter(pk=booking.pk, status=Booking.COMPLETED,
                                      influencer_commission__isnull=True)
                              .exclude(payment__refunds__isnull=False).first())
                    if locked is None:
                        continue
                    # Up to INFLUENCER_CODE_USES commissions per patient per
                    # influencer (2026-11-24); at 1, one per patient, any
                    # influencer, as first written. Caps orders paid before
                    # any of them was booked.
                    uses = settings.INFLUENCER_CODE_USES
                    earned = InfluencerCommission.objects.filter(booking__user_id=locked.user_id)
                    if uses > 1:
                        earned = earned.filter(influencer_id=booking.payment.influencer_id)
                    if earned.count() >= uses:
                        logger.warning('Booking %s: patient %s already earned %s promo '
                                       'commission(s); none for this one.',
                                       locked.id, locked.user_id, uses)
                        continue
                    _, created = InfluencerCommission.objects.get_or_create(
                        booking=locked,
                        defaults={'influencer_id': booking.payment.influencer_id,
                                  'amount': INFLUENCER_COMMISSION})
                written += created
            except Exception as exc:
                logger.exception('Influencer commission for booking %s failed: %s',
                                 booking.id, exc)
        return written

    def _send_staff_weekly(self) -> int:
        """Monday: WhatsApp each person what they earned last Mon-Sun (ROADMAP 71b).

        By booking date, earned rows only (amount > 0, not refunded). Sends
        nothing while WHATSAPP_TEMPLATE_STAFF_WEEKLY is blank (template not yet
        approved by Meta). A rerun the same day does not message twice.
        """
        if not settings.WHATSAPP_TEMPLATE_STAFF_WEEKLY:
            return 0
        from django.core.cache import cache
        from django.db.models import Count, Sum
        from notifications.whatsapp import send_staff_weekly_summary

        end = timezone.localdate() - timedelta(days=1)
        start = end - timedelta(days=6)
        rows = (earned_incentives()
                .filter(booking__date__range=(start, end))
                .values('hospital', 'staff')
                .annotate(total=Sum('amount'), n=Count('id')))
        sent = 0
        for r in rows:
            try:
                # ponytail: the cache can be evicted, worst case one duplicate
                # message; upgrade = a sent-on column.
                key = f'staff_weekly:{r["hospital"]}:{r["staff"] or "main"}:{start}'
                if not cache.add(key, 1, 8 * 86400):
                    continue
                hospital = Hospital.objects.get(pk=r['hospital'])
                staff = HospitalStaff.objects.get(pk=r['staff']) if r['staff'] else None
                send_staff_weekly_summary(hospital, staff, r['total'], r['n'], start, end)
                sent += 1
            except Exception as exc:
                cache.delete(key)                 # let a re-run today retry this person
                logger.exception('Weekly staff summary %s failed: %s', r, exc)
        return sent

    def _ledger_cancellations(self) -> int:
        """Step 3: the provider's unrefunded share of a cancelled FULL booking.

        A cancellation refunds pct x (provider fee + platform fee) and books the
        provider's part of that as Refund.doctor_loss; the rest of the provider
        fee, (1 - pct) x fee, 100% under the 2h cutoff, stayed with TokenWalla,
        ledgered to nobody (audit SCAN-2). Only a booking whose provider fee was
        collected ONLINE qualifies (SERVICE_ONLY has doctor_fee 0), and only one
        with a Refund row: with no record of what went back to the patient, this
        will not guess — it logs and leaves the booking PENDING.
        """
        cancelled = (
            Booking.objects
            .filter(status=Booking.CANCELLED,
                    doctor_payout_status=Booking.PAYOUT_PENDING,
                    payment__status=Payment.PAID,
                    payment__doctor_fee__gt=0)
            .select_related('doctor', 'payment', 'scan__center')
        )
        written = 0
        for booking in cancelled:
            payment = booking.payment
            refund = payment.refunds.first()
            if refund is None:
                logger.warning(
                    'Cancelled booking %s collected ₹%s for its provider online but '
                    'has no Refund row — not ledgered; left PENDING for a human.',
                    booking.id, payment.doctor_fee)
                continue
            retained = (Decimal(payment.doctor_fee) - Decimal(refund.doctor_loss)).quantize(
                Decimal('0.01'), rounding=ROUND_HALF_UP)
            if retained <= 0:
                # The whole provider fee went back to the patient: nothing owed.
                booking.doctor_payout_status = Booking.PAYOUT_PAID
                booking.save(update_fields=['doctor_payout_status'])
                continue
            owner = ledger_owner(booking)
            if owner is None:
                logger.error('Cancelled booking %s has no payout owner. Left PENDING on purpose.',
                             booking.id)
                continue
            try:
                if _ledger_once(booking, retained, DoctorLedger.CANCELLATION_RETAINED, owner):
                    written += 1
            except Exception as exc:
                logger.exception('Ledgering cancellation %s failed: %s', booking.id, exc)
        return written

    def _housekeeping(self):
        # Housekeeping: drop expired rate-limit counters.
        #
        # RateCounter.purge_expired() existed but was called from NOTHING except
        # its own test, so the table only ever grew — a permanent row for every
        # mobile that ever requested an OTP, every mobile that ever mistyped a
        # password, and every throttle ident ever seen. Rows are one-per-subject
        # and reset in place, so this is a slow leak rather than a blow-up, but
        # nothing was ever reclaiming it.
        #
        # Attached to this existing daily cron rather than given its own, the
        # same call made when the pass-expiry nudge needed a schedule. It runs
        # AFTER the ledger work and is wrapped, so a housekeeping failure can
        # never take down a money path — the payouts are the point of this
        # command, this is a passenger.
        try:
            purged = RateCounter.purge_expired()
            if purged:
                logger.info('Purged %s expired rate-limit counter(s).', purged)
        except Exception as exc:
            logger.warning('RateCounter purge failed (payouts unaffected): %s', exc)

        # Housekeeping: clear any doctor's running-late flag for the day.
        #
        # running_delay_minutes (Doctor Running Late, doctors.views.set_delay)
        # is same-day broadcast state with nothing else that clears it once the
        # doctor catches up — left alone, a forgotten delay would carry into
        # tomorrow's queue and mislead the next day's patients. This is the
        # only existing daily-cadence cron in the codebase (20:30 IST — after
        # clinics have closed for the day, though not literally midnight), so
        # the reset rides along here rather than getting its own service.
        try:
            reset = Doctor.objects.filter(running_delay_minutes__gt=0).update(
                running_delay_minutes=0, delay_updated_at=timezone.now(),
                running_delay_reason='')
            if reset:
                logger.info('Reset running-late flag for %s doctor(s).', reset)
        except Exception as exc:
            logger.warning('Doctor delay reset failed (payouts unaffected): %s', exc)
