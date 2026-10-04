"""
A provider's staff account cannot buy a booking — enforced where it counts.

The website hides every booking entry point from a `role='hospital'` account
and `RequireAuth` keeps it out of `/payment` (see `src/services/role.js`). That
is UX: it stops the offer, not the request. This file is about the layer a
client cannot route around, and about the one place the rule is deliberately
NOT applied.

The shape that matters most here is the LAST test. Gating `/verify/` would feel
more thorough and would be a bug: the card is already charged by then, so a
refusal strands the money — and an order created before this rule deployed
would never reconcile, because Railway migrates and ships in separate steps.
Captured money always gets its booking.
"""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from bookings.models import Booking
from doctors.models import Doctor
from hospitals.models import Hospital
from payments.fees import compute_fee_breakdown
from scans.models import Scan

User = get_user_model()

FUTURE_DATE = str(timezone.localdate() + timedelta(days=3))


class ProviderAccountCheckoutTests(TestCase):
    """One hospital, one doctor, one scan, and one account of each role."""

    def setUp(self):
        self.hospital = Hospital.objects.create(
            name='Apollo', city='Hyd', mobile='9000000701', password='x',
            status='active')
        self.centre = Hospital.objects.create(
            name='Vijaya Diagnostics', city='Hyd', mobile='9000000702',
            password='x', status='active', kind=Hospital.SCAN_CENTER,
            svc_scans=Hospital.CAP_ACTIVE)
        self.doctor = Doctor.objects.create(
            hospital=self.hospital, name='Dr Rao', specialization='GP',
            mobile='9000000703', fee=200, slots=['09:00 AM', '10:00 AM'],
            payment_collection_mode=Doctor.COLLECT_FULL)
        self.mri = Scan.objects.create(
            center=self.centre, name='MRI Brain', modality='MRI',
            price=4500, max_per_slot=1, slots=['09:00 AM'])

        # The hospital id a staff account manages lives in last_name, as a
        # string — the production convention.
        self.staff = User.objects.create(
            username='frontdesk', mobile='9000000704', role='hospital',
            last_name=str(self.hospital.id))
        self.patient = User.objects.create(
            username='pat', mobile='9000000705', role='patient')
        self.admin = User.objects.create(
            username='adm', mobile='9000000706', role='admin')

    def as_(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    # ── Refused before the gateway is touched ────────────────────────────────

    @mock.patch('payments.views.create_order')
    def test_a_doctor_checkout_is_refused_with_no_order_created(self, create_order):
        r = self.as_(self.staff).post(
            '/api/payment/create-order/', {'doctorId': self.doctor.id}, format='json')
        self.assertEqual(r.status_code, 403)
        self.assertIn('hospital account', r.json()['message'].lower())
        # The point of refusing at create-order: Razorpay is never called, so
        # there is no order anyone can later pay.
        create_order.assert_not_called()

    @mock.patch('payments.views.create_order')
    def test_a_scan_checkout_is_refused_too(self, create_order):
        r = self.as_(self.staff).post(
            '/api/payment/create-order/', {'scanId': self.mri.id}, format='json')
        self.assertEqual(r.status_code, 403)
        create_order.assert_not_called()

    @mock.patch('payments.views.create_order')
    def test_the_fixed_amount_plan_is_refused_too(self, create_order):
        """The ₹5 reschedule plan. It would 404 later anyway (a staff account
        owns no booking), but the refusal belongs before the gateway, not after
        — and one check at the top of post() cannot be forgotten by a branch
        added later."""
        r = self.as_(self.staff).post(
            '/api/payment/create-order/', {'amount': 5}, format='json')
        self.assertEqual(r.status_code, 403)
        create_order.assert_not_called()

    # Patched although the refusal means this never reaches the dispatch: if the
    # gate ever regresses, this test would create a booking and start the first
    # background thread, which then fails a LATER, UNRELATED test. The trap in
    # CLAUDE.md costs nothing to pre-empt and a session to diagnose. (Removing
    # the gate locally turned this run from 0.04s into 25s of live WhatsApp
    # attempts — that is what it looks like.)
    @mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
    def test_a_pass_redemption_is_refused_and_creates_no_booking(self):
        r = self.as_(self.staff).post(
            '/api/payment/pass/redeem/',
            {'booking': {'doctorId': self.doctor.id, 'date': FUTURE_DATE,
                         'slot': '09:00 AM'}},
            format='json')
        # 403, not the 400 the feature flag would give: the account is the
        # reason, whether or not the pass is on sale.
        self.assertEqual(r.status_code, 403)
        self.assertFalse(r.json()['success'])
        self.assertEqual(Booking.objects.count(), 0)

    # ── Everyone else is unaffected ──────────────────────────────────────────

    @mock.patch('payments.views.create_order',
                return_value={'order_id': 'order_p', 'key': 'rzp_test_x'})
    def test_a_patient_still_checks_out(self, _create_order):
        r = self.as_(self.patient).post(
            '/api/payment/create-order/', {'doctorId': self.doctor.id}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['order_id'], 'order_p')

    @mock.patch('payments.views.create_order',
                return_value={'order_id': 'order_a', 'key': 'rzp_test_x'})
    def test_an_admin_still_checks_out(self, _create_order):
        """Admins are patient-capable everywhere else in the product; support
        books to reproduce things. A gate that caught them would be a new
        restriction nobody asked for."""
        r = self.as_(self.admin).post(
            '/api/payment/create-order/', {'doctorId': self.doctor.id}, format='json')
        self.assertEqual(r.status_code, 200, r.content)

    # ── The carve-out: captured money always gets its booking ────────────────

    @mock.patch('payments.views._dispatch_booking_notifications', lambda b: None)
    @mock.patch('payments.views.confirm_order_paid')
    def test_an_already_paid_order_still_reconciles_for_a_hospital_account(self, confirm):
        """/verify/ is NOT gated, on purpose.

        This is the in-flight order: created before the rule existed (or by any
        other route), already charged. Refusing it here would keep the money
        and hand back nothing, which is strictly worse than honouring a booking
        nobody should have been able to start. Rejecting a payment AFTER capture
        is a bug in this codebase, twice removed; do not "tighten" this.
        """
        breakdown = compute_fee_breakdown(200, 'FULL')
        confirm.return_value = (
            True, 'rzp_pay_inflight', breakdown['final_amount'],
            {'plan': 'booking', 'doctor_fee': '200', 'user_id': str(self.staff.id)},
        )

        r = self.as_(self.staff).post('/api/payment/verify/', {
            'order_id': 'order_inflight',
            'booking': {'doctorId': self.doctor.id, 'date': FUTURE_DATE,
                        'slot': '09:00 AM'},
        }, format='json')

        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()['success'])
        booking = Booking.objects.get(payment_id='rzp_pay_inflight')
        self.assertEqual(booking.user_id, self.staff.id)
        self.assertEqual(booking.payment.final_amount, Decimal('225.37'))
