from django.contrib import admin, messages
from django.db import transaction
from django.utils.html import format_html
 
from .models import Hospital
 
 
@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    list_display  = ('name', 'kind', 'sells', 'city', 'mobile', 'license_number',
                     'status', 'booking_count', 'doctor_count', 'created')
    search_fields = ('name', 'city', 'mobile', 'license_number')
    # svc_* in the filters is how you find the approval queue: filter any of
    # them to PENDING to see who is waiting on you.
    list_filter   = ('status', 'kind',
                     'svc_consultations', 'svc_scans', 'svc_blood')
    actions       = ['approve_hospitals', 'reject_hospitals', 'safe_delete_hospitals',
                     'approve_pending_capabilities']

    @admin.display(description='Sells')
    def sells(self, obj):
        """What this provider offers, with anything awaiting you called out."""
        live    = [s for s in obj.SEGMENT_FIELD if obj.offers(s)]
        pending = [s for s, f in obj.SEGMENT_FIELD.items()
                   if getattr(obj, f) == obj.CAP_PENDING]
        if pending:
            return format_html(
                '{} <span style="color:#854F0B;font-weight:600">+{} pending</span>',
                ', '.join(live) or '—', ', '.join(pending))
        return ', '.join(live) or '—'

    @admin.action(description='Approve pending service capabilities')
    def approve_pending_capabilities(self, request, queryset):
        """Flip every PENDING capability on the selected rows to ACTIVE.

        Separate from approve_hospitals because they answer different questions:
        that one is "is this a real business", this one is "may they also sell
        this". A live hospital adding blood tests needs the second, not the first.
        """
        changed = 0
        with transaction.atomic():
            for hospital in queryset:
                fields = [f for f in hospital.SEGMENT_FIELD.values()
                          if getattr(hospital, f) == hospital.CAP_PENDING]
                if not fields:
                    continue
                for f in fields:
                    setattr(hospital, f, hospital.CAP_ACTIVE)
                hospital.save(update_fields=fields)
                changed += len(fields)
        if changed:
            self.message_user(request, f'Approved {changed} capability request(s).',
                              messages.SUCCESS)
        else:
            self.message_user(request, 'Nothing was pending on those rows.',
                              messages.WARNING)

        # ── Read-only computed columns ─────────────────────────────────────────────
 
    @admin.display(description='Bookings')
    def booking_count(self, obj):
        count = obj.bookings.count()
        active = obj.bookings.filter(status__in=['CONFIRMED', 'IN_PROGRESS']).count()
        if active:
            return format_html(
                '<span style="color:#854F0B;font-weight:600">{} ({} active)</span>',
                count, active
            )
        return count
 
    @admin.display(description='Doctors')
    def doctor_count(self, obj):
        return obj.doctors.count()
 
    # ── Bulk approve ───────────────────────────────────────────────────────────
 
    @admin.action(description='✅ Approve selected hospitals')
    def approve_hospitals(self, request, queryset):
        from django.contrib.auth import get_user_model
        User = get_user_model()
 
        updated = 0
        for hospital in queryset.exclude(status='active'):
            hospital.status = 'active'
            hospital.save(update_fields=['status'])
            # Activate the linked user so they can log in
            User.objects.filter(mobile=hospital.mobile).update(is_active=True)
            updated += 1
 
        self.message_user(
            request,
            f'{updated} hospital(s) approved and set to active.',
            messages.SUCCESS
        )
 
    # ── Bulk reject ────────────────────────────────────────────────────────────
 
    @admin.action(description='🚫 Reject selected hospitals')
    def reject_hospitals(self, request, queryset):
        from django.contrib.auth import get_user_model
        User = get_user_model()
 
        updated = 0
        for hospital in queryset.exclude(status='rejected'):
            hospital.status = 'rejected'
            hospital.save(update_fields=['status'])
            User.objects.filter(mobile=hospital.mobile).update(is_active=False)
            updated += 1
 
        self.message_user(
            request,
            f'{updated} hospital(s) rejected.',
            messages.WARNING
        )
 
    # ── Safe delete (the KEY fix for the screenshot problem) ──────────────────
 
    @admin.action(description='🗑 Safely delete selected hospitals (cancels active bookings first)')
    def safe_delete_hospitals(self, request, queryset):
        """
        Django admin's built-in delete hits `on_delete=PROTECT` on bookings
        and shows the ugly wall of protected-object links the user saw.
 
        This action instead:
          1. Cancels any waiting/in_progress bookings.
          2. Deletes all doctors (after cancelling their bookings too).
          3. Deletes the hospital record.
          4. Deletes the linked Django User.
 
        Everything runs in a single transaction so it either all succeeds or
        all rolls back.
        """
        from django.contrib.auth import get_user_model
        from bookings.models import Booking
 
        User = get_user_model()
 
        deleted_hospitals = []
        errors = []
 
        from payments.models import financial_rows_for

        for hospital in queryset:
            # Same guard the API force-delete has carried since it was found
            # there (hospitals/views.py), and the same one the User admin
            # applies. Step 2 below deletes this hospital's Bookings, and every
            # money model behind a Booking is CASCADE — so without this, one
            # click here erases every Payment row for the provider, the GST
            # charged on it, every Refund, and every PROCESSED PayoutBatch
            # carrying a hand-entered UTR. Skip and say what it would have
            # destroyed, rather than succeeding quietly.
            blocking = financial_rows_for(hospital=hospital)
            if blocking:
                detail = ', '.join(f'{n} {label}' for label, n in blocking.items())
                errors.append(
                    f'{hospital.name}: refusing to delete — this would destroy '
                    f'{detail}. Those rows are the record that money was '
                    f'collected, that GST was charged on it, and that payouts '
                    f'were wired; they must outlive the provider. Reject or '
                    f'deactivate instead.'
                )
                continue

            try:
                with transaction.atomic():
                    hospital_name = hospital.name
 
                    # Step 1 — cancel all active bookings for this hospital
                    Booking.objects.filter(
                        hospital=hospital,
                        status__in=['CONFIRMED', 'IN_PROGRESS']
                    ).update(status='CANCELLED')
 
                    # Step 2 — delete all bookings (now none are PROTECT-blocked)
                    Booking.objects.filter(hospital=hospital).delete()
 
                    # Step 3 — delete all doctors (bookings already gone)
                    hospital.doctors.all().delete()
 
                    # Step 4 — delete linked user
                    User.objects.filter(mobile=hospital.mobile).delete()
 
                    # Step 5 — delete the hospital
                    hospital.delete()
 
                    deleted_hospitals.append(hospital_name)
 
            except Exception as exc:
                errors.append(f'{hospital.name}: {exc}')
 
        if deleted_hospitals:
            self.message_user(
                request,
                f'Successfully deleted {len(deleted_hospitals)} hospital(s): '
                f'{", ".join(deleted_hospitals)}. '
                f'All associated bookings were cancelled and removed.',
                messages.SUCCESS
            )
 
        for err in errors:
            self.message_user(request, f'Error — {err}', messages.ERROR)
 
    # ── Override the default "delete_selected" to prevent the ugly error ───────
 
    def get_actions(self, request):
        actions = super().get_actions(request)
        # Remove the default "delete_selected" — users must use safe_delete instead
        if 'delete_selected' in actions:
            del actions['delete_selected']
        return actions
 
    # ── Prevent single-object delete from the change view too ─────────────────
 
    def has_delete_permission(self, request, obj=None):
        """Refuse to delete a hospital that carries money history.

        `delete_model` below deletes this hospital's Bookings to get around
        `on_delete=PROTECT`, and every money model behind a Booking is CASCADE
        (see payments.models.financial_rows_for). Blocking the button is how
        the User admin already handles the identical hole — greying it out is
        better than a `delete_model` with no way to report a refusal.

        Blocking rather than anonymising is deliberate: no migration, and it is
        reversible. Deactivate instead — that is what `status` exists for.
        """
        if obj is None:
            return super().has_delete_permission(request, obj)
        from payments.models import financial_rows_for
        if financial_rows_for(hospital=obj):
            return False
        return super().has_delete_permission(request, obj)


    def delete_model(self, request, obj):
        """
        Called when an admin clicks Delete on the hospital detail page.
        We override it to do the same safe cascade instead of hitting PROTECT.
        """
        from django.contrib.auth import get_user_model
        from bookings.models import Booking
 
        User = get_user_model()
 
        with transaction.atomic():
            # Cancel + delete bookings
            Booking.objects.filter(
                hospital=obj,
                status__in=['CONFIRMED', 'IN_PROGRESS']
            ).update(status='CANCELLED')
            Booking.objects.filter(hospital=obj).delete()
 
            # Delete doctors
            obj.doctors.all().delete()
 
            # Delete user
            User.objects.filter(mobile=obj.mobile).delete()
 
            # Delete hospital
            obj.delete()
 