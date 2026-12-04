"""
backend/payments/fees.py

Single source of truth for TokenWalla's money math.

TokenWalla charges the PATIENT and nobody else. Hospitals and doctors are never
billed and never have anything deducted: our entire revenue is the service fee
(platform + gateway) collected at checkout, and a doctor's payout is exactly the
consultation fee the patient paid online — see compute_fee_breakdown().

All arithmetic uses Decimal and rounds half-up to 2 places, so the figures
here exactly match what the patient sees on the receipt and what we settle.

Kept model-free (like razorpay_utils.py) so it's safe to import anywhere.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

# ── Patient-facing fee constants ──────────────────────────────────────────────
PLATFORM_FEE = Decimal('20.53')   # TokenWalla's flat platform fee (₹26.00 all-in with gateway + GST, from 2026-11-20)
GATEWAY_FEE  = Decimal('1.50')    # gateway passthrough, shown as a line item
GST_RATE     = Decimal('0.18')    # 18% GST

# SAC (Service Accounting Code) for the taxable service line on the GST invoice.
# 998551 — "Reservation services for … and related services". The doctor's
# consultation fee is a healthcare service and is GST-EXEMPT, so GST applies
# only to (platform_fee + gateway_fee).
SAC_CODE = '998551'

TWO_PLACES = Decimal('0.01')

# ── The Appointment Pass ──────────────────────────────────────────────────────
# ₹35 buys the SERVICE FEE for two bookings inside 30 days (the doctor's
# consultation fee is never part of it — see compute_fee_breakdown). The price
# is what the patient sees, so it is GST-INCLUSIVE and split backwards out of
# ₹35 rather than built up from a taxable base like a single booking is.
#
# It clears cost because only ONE gateway fee is paid across the two visits.
PASS_PRICE    = Decimal('40.00')   # ₹40 since 2026-11-20 (was ₹35)
PASS_BOOKINGS = 2
# DISPLAY ONLY (Vishnu, 2026-11-20): the struck-out "offer price" reference
# shown beside what is actually charged. Never used in any money math.
SERVICE_FEE_WAS = Decimal('35.00')   # beside the ₹26 booking
PASS_PRICE_WAS  = Decimal('55.00')   # beside the ₹40 pass
PASS_DAYS     = 30

# What a fee breakdown is doing about a pass.
PASS_BUY    = 'BUY'      # this checkout is buying one (service fee → ₹35)
PASS_REDEEM = 'REDEEM'   # a credit is paying the service fee (service fee → ₹0)

# ── Priority booking ──────────────────────────────────────────────────────────
# A doctor's hospital may sell a few seats per slot that are called first, at a
# price it sets (Doctor.priority_fee, 0 = off) inside this range. The fee is the
# PROVIDER's money — paid out in full like the consultation fee — but, unlike
# the consultation fee, it is GST-TAXABLE (decided 2026-10-13): GST on it is
# charged to the patient on top and filed by TokenWalla.
PRIORITY_FEE_MIN = 20
PRIORITY_FEE_MAX = 200
# TokenWalla's own 5% on a priority seat (Vishnu, 2026-11-26), charged to the
# PATIENT on top of the hospital's fee — the hospital still gets all of it. The
# seat's whole add-on (fee + 5% + GST on both) is rounded to a whole rupee and the
# paise go into our share, so ₹50 adds ₹62 (was ₹59). It joins platform_fee.
# Not on a pass visit (PASS_REDEEM): there a seat is fee + GST only, as before.
PRIORITY_SERVICE_RATE = Decimal('0.05')

# ── Stationery-shop discount (ROADMAP 72) ─────────────────────────────────────
# An approved shop that books a token for a walk-in customer pays ₹5.00 LESS in
# total. It comes out of TokenWalla's own platform fee only, taken BEFORE GST:
# platform 20.53 − 4.23 = 16.30, GST 18% × (16.30 + 1.50) = 3.20, total 21.00 vs
# 26.00. The doctor's fee, priority fee and payout are never touched.
SHOP_PLATFORM_DISCOUNT = Decimal('4.23')

# ── Influencer promo code (ROADMAP 81) ────────────────────────────────────────
# A patient's FIRST booking with an approved influencer's code pays ₹5.00 LESS in
# total, the same way as the shop discount: it comes out of TokenWalla's own
# platform fee before GST (20.53 − 4.23 = 16.30, GST 18% × (16.30 + 1.50) = 3.20,
# total 20.37 vs 25.37). The doctor's fee, priority fee and payout are never
# touched. The influencer is paid INFLUENCER_COMMISSION from TokenWalla's margin
# once that visit is COMPLETED — a server constant, never read from a request.
INFLUENCER_PLATFORM_DISCOUNT = Decimal('4.23')
INFLUENCER_COMMISSION        = Decimal('5.00')

# ── Staff incentive ───────────────────────────────────────────────────────────
# ROADMAP 60. TokenWalla pays one front-desk person per hospital this much for
# every booking where the patient paid our service fee online and the visit was
# COMPLETED. It comes out of OUR margin: no hospital or doctor is billed and the
# patient's price is unchanged. A server constant — never read from a request,
# never set per hospital. Bookings dated before STAFF_INCENTIVE_FROM (the
# cut-over) are never ledgered, so the first run cannot reach back over history.
#
# 8 Nov, not 7 Nov (the day #216 shipped): STAFF_INCENTIVE_ENABLED stayed off all
# of 7 Nov and was switched on at ~02:50 IST on 8 Nov, so no 7 Nov booking was
# ever meant to earn. A 7 Nov booking at a hospital with no staff UPI got no
# row from the 7 Nov run, and would have been paid ₹4.75 once a UPI appeared.
# Decided with Vishnu 2026-11-08: those are never paid.
# ₹7 since 2026-11-10 (Vishnu; was ₹4.75). The amount is written onto each
# StaffIncentive row when run_daily_payouts ledgers it, so rows already written at
# ₹4.75 keep that amount; only bookings ledgered from the first run after this
# ships earn ₹7. A booking held for want of a UPI is paid at the rate in force
# when it is finally ledgered.
STAFF_INCENTIVE      = Decimal('7.00')
STAFF_INCENTIVE_FROM = date(2026, 11, 8)


# ── Paid live queue (ROADMAP 104) ─────────────────────────────────────────────
# A ₹0 token (self check-in, desk walk-in) can pay ₹11 to follow its place in the
# queue on the patient's own phone. The price is GST-INCLUSIVE, like the pass:
# ₹5 goes to the hospital (never taxed here, never taken from the hospital), and
# GST is charged on TokenWalla's own ₹6 only. Server constants, never read from a
# request. The patient is the only one billed.
LIVE_QUEUE_PRICE          = Decimal('11.00')
LIVE_QUEUE_HOSPITAL_SHARE = Decimal('5.00')


def _q(amount) -> Decimal:
    """Quantize to 2 decimal places, rounding half-up (currency rounding)."""
    return Decimal(amount).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


FULL         = 'FULL'          # patient pays doctor_fee + service fee online
SERVICE_ONLY = 'SERVICE_ONLY'  # patient pays ONLY the service fee online


def compute_pass_split() -> dict:
    """Split the GST-INCLUSIVE pass price back into platform / gateway / GST.

        taxable  = 40.00 / 1.18            = 33.90
        gst      = 40.00 − taxable         =  6.10   (remainder, NOT taxable×18%)
        gateway  = the usual passthrough   =  1.50
        platform = taxable − gateway       = 32.40

    GST is taken as the REMAINDER on purpose: 29.66 × 0.18 rounds to 5.34 here,
    but that is luck, not arithmetic. Deriving it as the remainder guarantees the
    three lines always add up to exactly what the patient was charged, whatever
    the price is changed to later.
    """
    taxable  = _q(PASS_PRICE / (Decimal('1') + GST_RATE))
    gst      = _q(PASS_PRICE - taxable)
    gateway  = _q(GATEWAY_FEE)
    platform = _q(taxable - gateway)
    return {'platform_fee': platform, 'gateway_fee': gateway,
            'gst_amount': gst, 'taxable_value': taxable}


def compute_live_queue_split() -> dict:
    """Split the ₹11 live-queue price: ₹5 hospital, ₹6 ours (platform + gateway + GST).

        ours     = 11.00 − 5.00        = 6.00
        taxable  = 6.00 / 1.18         = 5.08
        gst      = 6.00 − taxable      = 0.92   (the remainder, like the pass)
        gateway  = the usual passthrough = 1.50
        platform = taxable − gateway   = 3.58

    GST is the REMAINDER so the lines always add up to exactly ₹11.00, whatever
    the constants are changed to later.
    """
    ours     = _q(LIVE_QUEUE_PRICE - LIVE_QUEUE_HOSPITAL_SHARE)
    taxable  = _q(ours / (Decimal('1') + GST_RATE))
    gst      = _q(ours - taxable)
    gateway  = _q(GATEWAY_FEE)
    platform = _q(taxable - gateway)
    return {'hospital_share': _q(LIVE_QUEUE_HOSPITAL_SHARE), 'platform_fee': platform,
            'gateway_fee': gateway, 'gst_amount': gst, 'taxable_value': taxable,
            'final_amount': _q(LIVE_QUEUE_PRICE)}


def pass_eligible(collection_mode) -> bool:
    """Can a pass be bought or spent on this provider?

    Universal: every collection mode is eligible. The pass always waives the
    SERVICE fee only, never the consultation fee. At a SERVICE_ONLY provider
    that makes a redemption a ₹0 booking with no gateway call. At a FULL
    provider the consultation fee is still charged — see
    views.RedeemPassView (which only ever handles the ₹0 case) and the paid
    redeem path in views._create_booking_order / VerifyPaymentView for the
    checkout that collects it.
    """
    return True


def compute_fee_breakdown(doctor_fee, collection_mode=SERVICE_ONLY,
                          pass_action=None, priority_fee=0, shop=False,
                          influencer=False) -> dict:
    """Split a doctor's consultation fee into the full patient bill.

        gst          = 18% × (platform_fee + gateway_fee)   # doctor_fee exempt
        final_amount = online_doctor_fee + platform_fee + gateway_fee + gst

    `collection_mode` (matches Doctor.payment_collection_mode) decides whether
    the doctor's consultation fee is charged online:

      FULL          → online_doctor_fee = doctor_fee. Opt-in: only an explicit
                      'FULL' collects the consultation fee online.
      SERVICE_ONLY  → online_doctor_fee = 0. This is what a blank, missing or
                      unrecognised mode means too — never collect a fee online
                      for a doctor nobody chose to collect for. The fee is
                      offline at the hospital, so nothing is captured online for
                      the doctor and no payout is owed. `offline_doctor_fee`
                      carries the amount payable at the clinic for the receipt.

    `pass_action` replaces the SERVICE-fee half of the bill, never the doctor's:

      PASS_BUY     → the ₹35 pass price stands in for this visit's service fee
      PASS_REDEEM  → the service fee is ₹0, already paid for by a pass credit

    `priority_fee` (a priority seat, either mode) is always charged online and
    is owed to the provider, so it is folded into the returned `doctor_fee` —
    the one number payouts, refund tiers and the late-cancel ledger read — and
    also reported on its own for the receipt. It is GST-taxable, so it joins
    `taxable_value`. 0 leaves every figure exactly as it was. TokenWalla's 5%
    on it (PRIORITY_SERVICE_RATE) joins `platform_fee`, except on a pass visit.

    Returns Decimals (2dp). `doctor_fee` may be an int/str/Decimal.
    Example: doctor_fee=200, FULL → total 226.00; SERVICE_ONLY → total 26.00;
    SERVICE_ONLY + PASS_BUY → 40.00; SERVICE_ONLY + PASS_REDEEM → 0.00;
    SERVICE_ONLY + priority 50 → 88.00.
    """
    doctor_fee   = _q(doctor_fee)
    priority_fee = _q(priority_fee or 0)
    service_only = (collection_mode != FULL)   # blank/unknown ⇒ service only
    online_doctor_fee  = _q(0) if service_only else doctor_fee
    offline_doctor_fee = doctor_fee if service_only else _q(0)

    # One discount per booking: a shop already has its own ₹5, so the two never
    # stack (create-order refuses the mix; this stops a wrong price if it slips).
    if shop and influencer:
        raise ValueError('A shop booking cannot also use an influencer code.')
    shop_discount = _q(0)
    influencer_discount = _q(0)
    if pass_action == PASS_BUY:
        # The service fee for this visit is replaced by the pass price.
        split = compute_pass_split()
        platform_fee, gateway_fee = split['platform_fee'], split['gateway_fee']
        taxable, gst_amount       = split['taxable_value'], split['gst_amount']
    elif pass_action == PASS_REDEEM:
        # A credit already paid for this visit's service fee — charge nothing
        # for it. With an eligible (service-only) provider that makes the whole
        # bill ₹0, which is why redemption never touches the gateway.
        platform_fee = gateway_fee = taxable = gst_amount = _q(0)
    else:
        shop_discount = SHOP_PLATFORM_DISCOUNT if shop else _q(0)
        # Only a plain booking: a pass already replaces the service fee.
        influencer_discount = INFLUENCER_PLATFORM_DISCOUNT if influencer else _q(0)
        platform_fee = _q(PLATFORM_FEE) - shop_discount - influencer_discount
        gateway_fee  = _q(GATEWAY_FEE)
        taxable      = platform_fee + gateway_fee        # doctor_fee is exempt
        gst_amount   = _q(taxable * GST_RATE)
    if priority_fee:
        # Its own add-on, never re-derived from the pass's GST-inclusive split,
        # so every pass branch above stays exactly what it was.
        # A pass visit skips our 5% (Vishnu, 2026-11-26): the pass already waives
        # TokenWalla's service fee, and platform_fee must stay 0 there, because
        # `platform_fee > 0` is what keeps pass visits from earning the staff ₹7.
        if pass_action != PASS_REDEEM:
            # Fee + 5% + GST, rounded to the rupee, then split back like the
            # pass price: GST is the remainder so the lines add up exactly.
            added = (priority_fee * (1 + PRIORITY_SERVICE_RATE) * (1 + GST_RATE)
                     ).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
            p_taxable = _q(added / (1 + GST_RATE))
            p_gst     = _q(added - p_taxable)
            platform_fee = platform_fee + (p_taxable - priority_fee)   # ours
        else:
            p_taxable, p_gst = priority_fee, _q(priority_fee * GST_RATE)
        taxable    = taxable + p_taxable
        gst_amount = _q(gst_amount + p_gst)
        online_doctor_fee = online_doctor_fee + priority_fee
    final_amount = _q(online_doctor_fee + platform_fee + gateway_fee + gst_amount)
    shop_saving = _q(0)
    influencer_saving = _q(0)
    if shop_discount or influencer_discount:
        full = compute_fee_breakdown(doctor_fee, collection_mode, pass_action, priority_fee)
        shop_saving = _q(full['final_amount'] - final_amount) if shop_discount else _q(0)
        influencer_saving = (_q(full['final_amount'] - final_amount)
                             if influencer_discount else _q(0))
    return {
        # `doctor_fee` is the amount charged ONLINE and owed to the provider
        # (what payout logic reads) — consultation fee + any priority fee.
        'doctor_fee':   online_doctor_fee,
        'priority_fee': priority_fee,
        'offline_doctor_fee': offline_doctor_fee,  # payable at clinic (SERVICE_ONLY)
        # Canonical, never the raw input — a blank/unknown mode is reported as
        # SERVICE_ONLY so the receipt and Payment row match what was charged.
        'collection_mode':    FULL if not service_only else SERVICE_ONLY,
        'platform_fee': platform_fee,
        'gateway_fee':  gateway_fee,
        'taxable_value': taxable,       # GST-taxable portion (platform + gateway + priority)
        'gst_amount':   gst_amount,
        'final_amount': final_amount,
        'gst_rate':     GST_RATE,
        'sac_code':     SAC_CODE,
        'pass_action':  pass_action or '',
        'shop_discount': shop_discount,
        'shop_saving':   shop_saving,
        'influencer_discount': influencer_discount,
        'influencer_saving':   influencer_saving,
    }


def compute_doctor_payout(doctor_fee) -> Decimal:
    """Doctor's take-home for one completed booking — the whole online fee.

    Nothing is deducted. TokenWalla's revenue comes from the patient's service
    fee, never from the doctor's consultation fee.
    """
    return _q(doctor_fee)
