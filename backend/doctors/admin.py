# backend/doctors/admin.py
# ─────────────────────────────────────────────────────────────────────────────
# Custom admin for Doctors that:
#  1. Replaces the default delete with a safe cascade that cancels bookings first.
#  2. Shows live booking count + availability toggle.
#  3. Never shows the ugly ProtectedError wall.
# ─────────────────────────────────────────────────────────────────────────────

from django.contrib import admin, messages
from django.db import transaction
from django.utils.html import format_html

from .models import Doctor


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display  = ('name', 'specialization', 'experience', 'mobile',
                     'available', 'hospital', 'active_bookings', 'total_bookings')
    list_filter   = ('available', 'specialization')
    search_fields = ('name', 'specialization', 'keywords', 'mobile', 'hospital__name')
    actions       = ['mark_available', 'mark_unavailable', 'safe_delete_doctors']

    # ── Slots and days ─────────────────────────────────────────────────────────

    def save_model(self, request, obj, form, change):
        """Changing a doctor's slots or days here tells the patients on the
        removed times, the same as the hospital's own form (the API's
        perform_update). Read the row first: `obj` already carries the new values."""
        from .views import _tell_timing_change, _timing_of
        before = _timing_of(Doctor.objects.get(pk=obj.pk)) if change else None
        super().save_model(request, obj, form, change)
        if change:
            _tell_timing_change(obj, before)

    # ── Booking count columns ──────────────────────────────────────────────────

    @admin.display(description='Active')
    def active_bookings(self, obj):
        count = obj.bookings.filter(status__in=['CONFIRMED', 'IN_PROGRESS']).count()
        if count:
            return format_html(
                '<span style="color:#854F0B;font-weight:700;background:#FAEEDA;'
                'padding:2px 8px;border-radius:6px">{} active</span>',
                count
            )
        return format_html('<span style="color:#64748B">0</span>')

    @admin.display(description='All-time')
    def total_bookings(self, obj):
        return obj.bookings.count()

    # ── Availability toggles ───────────────────────────────────────────────────

    @admin.action(description='✅ Mark selected doctors as Available')
    def mark_available(self, request, queryset):
        updated = queryset.update(available=True)
        self.message_user(request, f'{updated} doctor(s) marked as available.', messages.SUCCESS)

    @admin.action(description='⛔ Mark selected doctors as Unavailable')
    def mark_unavailable(self, request, queryset):
        updated = queryset.update(available=False)
        self.message_user(request, f'{updated} doctor(s) marked as unavailable.', messages.WARNING)

    # ── Safe delete (fixes "Delete failed. The doctor may have active bookings") ──

    @admin.action(description='🗑 Safely delete selected doctors (cancels bookings first)')
    def safe_delete_doctors(self, request, queryset):
        """
        The frontend error "Delete failed. The doctor may have active bookings."
        comes from the DoctorViewSet.destroy() guard in doctors/views.py.
        This admin action bypasses that by cancelling bookings first.
        """
        from bookings.models import Booking

        from payments.models import financial_rows_for

        deleted = []
        errors  = []

        for doctor in queryset:
            # Same guard the API force-delete carries (doctors/views.py) and the
            # User admin applies. Deleting this doctor's Bookings below cascades
            # into Payment, Refund, ReschedulePayment, DoctorLedger and
            # PayoutBatch — so without this, one click erases the record that
            # money was collected, that GST was charged, and that a payout was
            # wired, and the admin reports simply drop by that amount.
            blocking = financial_rows_for(doctor=doctor)
            if blocking:
                detail = ', '.join(f'{n} {label}' for label, n in blocking.items())
                errors.append(
                    f'{doctor.name}: refusing to delete — this would destroy '
                    f'{detail}. Those rows must outlive the doctor. Mark them '
                    f'unavailable instead.'
                )
                continue

            try:
                with transaction.atomic():
                    # Cancel active bookings first
                    cancelled = Booking.objects.filter(
                        doctor=doctor,
                        status__in=['CONFIRMED', 'IN_PROGRESS']
                    ).update(status='CANCELLED')

                    # Delete all booking records for this doctor
                    Booking.objects.filter(doctor=doctor).delete()

                    name = doctor.name
                    doctor.delete()
                    deleted.append(f'{name} (cancelled {cancelled} active booking(s))')

            except Exception as exc:
                errors.append(f'{doctor.name}: {exc}')

        if deleted:
            self.message_user(
                request,
                f'Deleted {len(deleted)} doctor(s). Details: {"; ".join(deleted)}.',
                messages.SUCCESS
            )
        for err in errors:
            self.message_user(request, f'Error — {err}', messages.ERROR)

    # ── Remove dangerous default delete ───────────────────────────────────────

    def get_actions(self, request):
        actions = super().get_actions(request)
        if 'delete_selected' in actions:
            del actions['delete_selected']
        return actions

    # ── Single-object delete override ─────────────────────────────────────────

    def has_delete_permission(self, request, obj=None):
        """Refuse to delete a doctor who carries money history.

        `delete_model` below deletes this doctor's Bookings to get around
        `on_delete=PROTECT`, and every money model behind a Booking is CASCADE
        (payments.models.financial_rows_for). Mirrors the hospital and User
        admins — the button greys out rather than succeeding destructively.
        """
        if obj is None:
            return super().has_delete_permission(request, obj)
        from payments.models import financial_rows_for
        if financial_rows_for(doctor=obj):
            return False
        return super().has_delete_permission(request, obj)


    def delete_model(self, request, obj):
        from bookings.models import Booking
        with transaction.atomic():
            Booking.objects.filter(
                doctor=obj,
                status__in=['CONFIRMED', 'IN_PROGRESS']
            ).update(status='CANCELLED')
            Booking.objects.filter(doctor=obj).delete()
            obj.delete()