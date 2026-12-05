"""
Scan CRUD — the diagnostic-service analogue of doctors/views.py.

Public read, centre-staff write, with the same ownership rules: a centre may
only touch its own scans. Deliberately mirrors DoctorViewSet rather than
inventing a second shape, so anyone who knows one knows the other.
"""
import logging
import threading
from datetime import datetime

from django.db import transaction
from django.db.models import Count, F, ProtectedError, Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from hospitals.models import (
    Hospital, exclude_test_hospitals, show_test_hospitals_to,
)
from tokenwalla.pagination import OptionalPagination
from tokenwalla.permissions import IsHospitalStaff, IsScanOwnerCenterOrAdmin
from tokenwalla.utils import claim_tap, cutoff_hours_for, is_slot_bookable, open_on_day, within_booking_window

from . import importer
from .models import Scan, ScanReport
from .serializers import ScanReportSerializer, ScanSerializer

logger = logging.getLogger('tokenwalla')


class ScanViewSet(viewsets.ModelViewSet):
    serializer_class = ScanSerializer
    # See DoctorViewSet: the global PAGE_SIZE=50 capped this list and no client
    # follows `next`, so scan 51 was invisible rather than absent.
    pagination_class = OptionalPagination
    permission_classes = [AllowAny]

    _PUBLIC_ACTIONS = {'list', 'retrieve', 'slot_availability', 'record_view'}

    def get_permissions(self):
        if self.action in self._PUBLIC_ACTIONS:
            return [AllowAny()]
        if self.action == 'create':
            # No object yet — ownership of the target centre is enforced inside
            # create() against the submitted `center` field.
            return [IsAuthenticated(), IsHospitalStaff()]
        if self.action in ('update', 'partial_update', 'destroy'):
            return [IsAuthenticated(), IsHospitalStaff(), IsScanOwnerCenterOrAdmin()]
        return super().get_permissions()

    def get_queryset(self):
        # Popular first, then id — the id tiebreak keeps the order total, which
        # pagination needs. Same reasoning as DoctorViewSet.
        qs = Scan.objects.select_related('center').order_by('-view_count', 'id')

        center_id = self.request.query_params.get('center')
        if center_id:
            qs = qs.filter(center_id=center_id)

        modality = (self.request.query_params.get('modality') or '').strip()
        if modality:
            qs = qs.filter(modality__iexact=modality)

        # A scan is only bookable where the owner still SELLS scans. If the
        # capability was switched off (or is merely PENDING) after the row was
        # created, the scan is unbookable — the whole patient flow keys off it —
        # so it must not be listed either. Note this asks the capability, not
        # `kind`: a hospital with a scanning wing is kind=HOSPITAL and its scans
        # are perfectly bookable.
        qs = qs.filter(
            Q(center__svc_scans=Hospital.CAP_ACTIVE)
            | Q(center__svc_blood=Hospital.CAP_ACTIVE)
        )

        # Same demo-fixture rule as doctors: internal [TEST] centres are not
        # patient-facing, but stay visible to their own staff and to admins.
        if not show_test_hospitals_to(getattr(self.request, 'user', None)):
            qs = exclude_test_hospitals(qs, field='center__name')
            # ROADMAP 21, the centre half: a pending or rejected centre kept
            # every one of its scans in the public list. Same staff/admin gate
            # as above, for the same reason — see DoctorViewSet.get_queryset.
            qs = qs.filter(center__status='active')
        return qs

    # ── Popularity ────────────────────────────────────────────────────────────

    @action(detail=True, methods=['post'], url_path='view', permission_classes=[AllowAny])
    def record_view(self, request, pk=None):
        """Count one patient opening this scan. Mirrors DoctorViewSet.record_view:
        public (most browsing happens before login) and a single atomic UPDATE
        via F() so two concurrent opens can't lose a count, at most once per
        visitor per hour (claim_tap)."""
        key = claim_tap(request, 'scan', pk)
        if key is None:
            return Response(status=status.HTTP_204_NO_CONTENT)
        updated = Scan.objects.filter(pk=pk).update(view_count=F('view_count') + 1)
        if not updated:
            from django.core.cache import cache
            cache.delete(key)
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)

    # ── Slot availability ─────────────────────────────────────────────────────

    @action(detail=True, methods=['get'], url_path='slot-availability')
    def slot_availability(self, request, pk=None):
        """
        GET /api/scans/<id>/slot-availability/?date=YYYY-MM-DD

            { "09:00 AM": { "booked": 1, "max": 1, "full": true, "too_soon": false } }

        Identical contract to the doctor endpoint so the front end can drive the
        same slot grid from either. `full` also covers a slot starting within
        BOOKING_CUTOFF_HOURS, so a slot that is about to happen cannot be booked.

        Counts bookings by SCAN, not by centre: an MRI and a blood draw run on
        different machines at the same time, which is exactly why slots live on
        Scan rather than on the centre.
        """
        from bookings.models import Booking

        scan = self.get_object()
        date = request.query_params.get('date', '').strip()

        if not date:
            return Response(
                {'error': 'date query param is required (YYYY-MM-DD)'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            datetime.strptime(date, '%Y-%m-%d')
        except ValueError:
            return Response(
                {'error': 'Invalid date format. Expected YYYY-MM-DD.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        counts = (
            Booking.objects
            .filter(scan=scan, date=date, status__in=['CONFIRMED', 'IN_PROGRESS'])
            .values('slot')
            .annotate(count=Count('id'))
        )
        booked_map = {row['slot']: row['count'] for row in counts}

        # Beyond max_days_ahead nothing is bookable. Marked `full` as well so an
        # installed app, which has never heard of `too_far`, greys the slots out.
        too_far = not within_booking_window(scan, date)
        # A day the scan doesn't work: closed (full + closed_day) for old clients too.
        closed_day = not open_on_day(scan, date)
        result = {}
        for slot in (scan.slots or []):
            booked = booked_map.get(slot, 0)
            capacity_full = booked >= scan.max_per_slot
            too_soon = not is_slot_bookable(date, slot, cutoff_hours_for(scan))
            result[slot] = {
                'booked': booked,
                'max': scan.max_per_slot,
                'too_soon': too_soon,
                'too_far': too_far,
                'closed_day': closed_day,
                'full': capacity_full or too_soon or too_far or closed_day,
            }
        return Response(result)

    # ── Write ─────────────────────────────────────────────────────────────────

    def create(self, request, *args, **kwargs):
        # A centre account may only add scans under its OWN centre; admins (or
        # staff) may create for any. Mirrors DoctorViewSet.create.
        user = request.user
        if not (getattr(user, 'role', None) == 'admin' or user.is_staff):
            own_center_id = str(getattr(user, 'last_name', '') or '')
            if str(request.data.get('center', '')) != own_center_id:
                return Response(
                    {'message': 'You can only add scans to your own centre.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning('Scan create validation failed: %s', serializer.errors)
            return Response(
                {'message': 'Validation failed', 'errors': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )
        self.perform_create(serializer)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    # ── Bulk import from a CSV price list ─────────────────────────────────────
    # Two additive endpoints: preview (saves nothing) then import (the rows the
    # centre ticked). Parsing/validation lives in scans.importer.

    def _import_centre(self, request):
        """(centre, None) or (None, error Response). Same ownership rule as
        create(): a centre account may use only its OWN centre, admins any."""
        data, user = request.data, request.user
        if not isinstance(data, dict):
            return None, Response({'message': 'Invalid request.'}, status=400)
        raw = data.get('center', '')
        if not (getattr(user, 'role', None) == 'admin' or user.is_staff):
            if str(raw) != str(getattr(user, 'last_name', '') or ''):
                return None, Response(
                    {'message': 'You can only import tests into your own centre.'},
                    status=status.HTTP_403_FORBIDDEN)
        try:
            return Hospital.objects.get(pk=int(raw)), None
        except (TypeError, ValueError, OverflowError, Hospital.DoesNotExist):
            return None, Response({'message': 'Centre not found.'}, status=400)

    @action(detail=False, methods=['post'], url_path='import-preview',
            parser_classes=[MultiPartParser, FormParser],
            permission_classes=[IsAuthenticated, IsHospitalStaff])
    def import_preview(self, request):
        """POST /api/scans/import-preview/  (multipart: center, file=<.csv>)

        Reads the file and says what importing it WOULD do. Writes nothing.
        """
        centre, err = self._import_centre(request)
        if err:
            return err
        if not centre.sells_scans:
            return Response(
                {'message': f'"{centre.name}" does not offer scans or tests yet.'},
                status=status.HTTP_400_BAD_REQUEST)
        upload = request.FILES.get('file')
        if not upload:
            return Response({'message': 'Choose a .csv file to upload.'}, status=400)
        try:
            importer.check_file(upload.name, upload.size)
            return Response(importer.build_preview(
                upload.read(importer.MAX_BYTES + 1),
                Scan.objects.filter(center=centre).values_list('name', flat=True)))
        except importer.ImportFileError as exc:
            return Response({'message': str(exc)}, status=400)

    @action(detail=False, methods=['post'], url_path='import', parser_classes=[JSONParser],
            permission_classes=[IsAuthenticated, IsHospitalStaff])
    def bulk_import(self, request):
        """POST /api/scans/import/  { center, rows: [{name, modality, price,
        duration_minutes, prep_instructions}] }

        The client sends back the rows the centre ticked, possibly edited, so
        NOTHING in them is trusted: every row is re-checked, then run through
        ScanSerializer (sells_scans, price, name). One bad row => 400 and nothing
        is created. Imported tests have no slots (walk-in until the centre adds
        some) and ALWAYS the model-default SERVICE_ONLY — the mode is never read
        from the request, so an import can never put a centre into FULL.
        """
        centre, err = self._import_centre(request)
        if err:
            return err
        rows = request.data.get('rows')
        if not isinstance(rows, list) or not rows:
            return Response({'message': 'Choose at least one test to add.'}, status=400)
        if len(rows) > importer.MAX_ROWS:
            return Response(
                {'message': f'Too many tests at once (maximum {importer.MAX_ROWS}).'}, status=400)

        ready, problems = [], []
        for i, row in enumerate(rows):
            if not isinstance(row, dict):
                problems.append({'index': i, 'name': '',
                                 'errors': {'non_field_errors': ['Not a valid row.']}})
                continue
            clean, errs = importer.clean_fields(
                row.get('name'), row.get('modality'), row.get('price'),
                row.get('duration_minutes'), row.get('prep_instructions'))
            serializer = None
            if not errs:
                serializer = ScanSerializer(data={
                    **clean, 'center': centre.id, 'slots': [], 'days': []})
                if not serializer.is_valid():
                    errs = dict(serializer.errors)
            if errs:
                problems.append({'index': i, 'name': clean['name'], 'errors': errs})
            else:
                ready.append((clean['name'], serializer))
        if problems:
            return Response(
                {'message': 'Some tests could not be added, so none were. Fix them and try again.',
                 'errors': problems},
                status=status.HTTP_400_BAD_REQUEST)

        created, skipped = [], []
        with transaction.atomic():
            # Serialise concurrent imports for this centre so two clicks (or two
            # tabs) cannot both pass the duplicate check and both insert.
            Hospital.objects.select_for_update().get(pk=centre.pk)
            listed = {importer.norm_name(n) for n in
                      Scan.objects.filter(center=centre).values_list('name', flat=True)}
            for name, serializer in ready:
                key = importer.norm_name(name)
                if key in listed:
                    skipped.append({'name': name, 'reason': 'Already listed'})
                    continue
                listed.add(key)
                serializer.save()
                created.append(serializer.data)
        logger.info('Scan import: centre %s created %s, skipped %s, by user %s',
                    centre.id, len(created), len(skipped), request.user.id)
        return Response({'created': len(created), 'skipped': skipped, 'scans': created},
                        status=status.HTTP_201_CREATED)

    # ── Bulk edit / delete (the dashboard's Select mode) ──────────────────────
    # Same ownership rule as the single-row routes (IsScanOwnerCenterOrAdmin, run
    # per row) and the same ScanSerializer validation. Nothing that moves money
    # is editable here: `payment_collection_mode` and `center` are not in the
    # allow-list, so a bulk edit can never put a centre into FULL.

    BULK_EDITABLE = ('price', 'available', 'slots', 'days', 'prep_instructions')

    def _bulk_scans(self, request, ids):
        """(scans, None) or (None, error Response) for a list of ids. Call inside
        transaction.atomic(): the rows are locked. Refuses the whole request if
        any id is repeated, missing, or belongs to another centre."""
        if (not isinstance(ids, list) or not ids
                or any(not isinstance(i, int) or isinstance(i, bool) for i in ids)):
            return None, Response({'message': 'Choose at least one test.'}, status=400)
        if len(set(ids)) != len(ids):
            return None, Response({'message': 'Each test can be listed once.'}, status=400)
        if len(ids) > importer.MAX_ROWS:
            return None, Response(
                {'message': f'Too many tests at once (maximum {importer.MAX_ROWS}).'}, status=400)
        scans = list(Scan.objects.select_for_update().filter(pk__in=ids))
        if len(scans) != len(ids):
            return None, Response(
                {'message': 'Some of these tests no longer exist. Refresh the list and try again.'},
                status=status.HTTP_404_NOT_FOUND)
        perm = IsScanOwnerCenterOrAdmin()
        if not all(perm.has_object_permission(request, self, s) for s in scans):
            return None, Response({'message': perm.message}, status=status.HTTP_403_FORBIDDEN)
        return scans, None

    @action(detail=False, methods=['post'], url_path='bulk-update', parser_classes=[JSONParser],
            permission_classes=[IsAuthenticated, IsHospitalStaff])
    def bulk_update(self, request):
        """POST /api/scans/bulk-update/  { rows: [{id, price?, available?, slots?,
        days?, prep_instructions?}] }

        The client works out each row's final values (a +10% price change differs
        per test), so one row per test. Every row is validated like a PATCH; one
        bad row => 400 and nothing is saved.
        """
        rows = request.data.get('rows') if isinstance(request.data, dict) else None
        if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
            return Response({'message': 'Choose at least one test.'}, status=400)
        with transaction.atomic():
            scans, err = self._bulk_scans(request, [r.get('id') for r in rows])
            if err:
                return err
            by_id = {s.id: s for s in scans}
            ready, problems = [], []
            for row in rows:
                scan = by_id[row['id']]
                changes = {k: row[k] for k in self.BULK_EDITABLE if k in row}
                serializer = ScanSerializer(scan, data=changes, partial=True)
                if not changes:
                    problems.append({'id': scan.id, 'name': scan.name,
                                     'errors': {'non_field_errors': ['Nothing to change.']}})
                elif serializer.is_valid():
                    ready.append(serializer)
                else:
                    problems.append({'id': scan.id, 'name': scan.name,
                                     'errors': dict(serializer.errors)})
            if problems:
                return Response(
                    {'message': 'Some tests could not be updated, so none were.',
                     'errors': problems},
                    status=status.HTTP_400_BAD_REQUEST)
            for serializer in ready:
                serializer.save()
        logger.info('Scan bulk update: %s scans by user %s', len(ready), request.user.id)
        return Response({'updated': len(ready)})

    @action(detail=False, methods=['post'], url_path='bulk-delete', parser_classes=[JSONParser],
            permission_classes=[IsAuthenticated, IsHospitalStaff])
    def bulk_delete(self, request):
        """POST /api/scans/bulk-delete/  { ids: [..] }  ->  { deleted, hidden }

        A test that has ever been booked cannot be deleted (Booking.scan is
        PROTECT, so its history stays intact); it is hidden from patients
        instead. Catching ProtectedError per row, rather than asking up front,
        also covers a booking that lands between the check and the delete.
        """
        ids = request.data.get('ids') if isinstance(request.data, dict) else None
        deleted = hidden = 0
        with transaction.atomic():
            scans, err = self._bulk_scans(request, ids)
            if err:
                return err
            for scan in scans:
                try:
                    with transaction.atomic():
                        scan.delete()
                    deleted += 1
                except ProtectedError:
                    Scan.objects.filter(pk=scan.pk).update(available=False)
                    hidden += 1
        logger.info('Scan bulk delete: %s deleted, %s hidden by user %s',
                    deleted, hidden, request.user.id)
        return Response({'deleted': deleted, 'hidden': hidden})


# ── Reports ───────────────────────────────────────────────────────────────────

def _notify_report_ready_async(report):
    """Tell the patient their report is up — push + WhatsApp, off-thread.

    THIS IS THE FIFTH BACKGROUND THREAD IN THE CODEBASE, and it does a DB write
    (WhatsAppLog, plus stamping notified_at). Any test that reaches the report
    upload endpoint MUST patch `scans.views._notify_report_ready_async`, or the
    thread outlives the test, opens its own connection, and collides with a
    LATER, UNRELATED test's first write against the shared-cache in-memory
    SQLite — failing a different test about one run in four. See CLAUDE.md.
    """
    def _run():
        from django.db import connection
        from django.utils import timezone as tz
        from notifications.push import push_scan_report_ready
        from notifications.whatsapp import send_scan_report_ready
        try:
            booking = report.booking
            try:
                push_scan_report_ready(booking)
            except Exception as exc:
                logger.warning('scan report push failed for %s: %s', report.id, exc)
            try:
                send_scan_report_ready(booking)
            except Exception as exc:
                logger.warning('scan report WhatsApp failed for %s: %s', report.id, exc)
            ScanReport.objects.filter(pk=report.pk).update(notified_at=tz.now())
        except Exception as exc:
            logger.exception('scan report notify failed for %s: %s', report.id, exc)
        finally:
            connection.close()

    threading.Thread(target=_run, name=f'scan-report-{report.id}', daemon=True).start()



# What a provider is allowed to hand a patient. An allow-list rather than a
# block-list because this is a trust boundary: the file is stored under our
# domain and handed back to a phone that will open it. .html and .svg execute in
# a WebView, and an Office macro executes on a laptop — none of them are things
# a hospital needs to send.
ALLOWED_UPLOAD_EXTS = {
    '.pdf', '.jpg', '.jpeg', '.png', '.webp', '.heic', '.heif',
}
MAX_UPLOAD_BYTES = 15 * 1024 * 1024      # 15 MB — a chest CT PDF is ~5 MB


def _reject_file(upload):
    """Return an error string if this upload is not something we will store."""
    name = (getattr(upload, 'name', '') or '').lower()
    ext  = name[name.rfind('.'):] if '.' in name else ''
    if ext not in ALLOWED_UPLOAD_EXTS:
        return ('Only PDF and image files can be shared '
                '(PDF, JPG, PNG, WEBP, HEIC).')
    if (getattr(upload, 'size', 0) or 0) > MAX_UPLOAD_BYTES:
        return 'The file is too large. Maximum size is 15 MB.'
    return None


def _may_see_report(user, booking):
    """Who is allowed anywhere near a scan report.

    A scan report is medical PII, so this is an allow-list of three, checked on
    every single request rather than once at upload:

      * the patient the booking belongs to,
      * the centre that produced it (its own staff account, and no other
        centre's — the hospital id a staff user manages lives in
        User.last_name, the same convention every other owner check here uses),
      * an admin.

    Deliberately NOT "anyone with the link": the storage URL is never exposed,
    precisely so that forwarding a WhatsApp message cannot leak a report.
    """
    if not user or not user.is_authenticated:
        return False
    if getattr(user, 'role', None) == 'admin' or user.is_staff:
        return True
    if booking.user_id == user.id:
        return True
    return (
        getattr(user, 'role', None) == 'hospital'
        and str(getattr(user, 'last_name', '')) == str(booking.hospital_id)
    )


def _is_centre_staff(user, booking):
    """Only the centre that ran the scan may UPLOAD. A patient may read their
    own report but must never be able to publish one."""
    if not user or not user.is_authenticated:
        return False
    if getattr(user, 'role', None) == 'admin' or user.is_staff:
        return True
    return (
        getattr(user, 'role', None) == 'hospital'
        and str(getattr(user, 'last_name', '')) == str(booking.hospital_id)
    )


class ScanReportListCreateView(APIView):
    """GET  /api/bookings/<pk>/reports/   — list (patient, centre or admin)
    POST /api/bookings/<pk>/reports/   — upload (centre or admin only)
    """
    permission_classes = [IsAuthenticated]
    parser_classes     = [MultiPartParser, FormParser, JSONParser]
    # `delete` below takes a report_id, which the LIST url does not supply — a
    # DELETE here raised an uncaught TypeError (500) instead of 405. The detail
    # subclass overrides this with ['delete', 'options'].
    http_method_names  = ['get', 'post', 'head', 'options']

    def _booking(self, pk):
        from bookings.models import Booking
        return get_object_or_404(
            Booking.objects.select_related('user', 'hospital', 'scan'), pk=pk)

    def get(self, request, pk):
        booking = self._booking(pk)
        if not _may_see_report(request.user, booking):
            # 404, not 403: a 403 confirms the booking exists, which is itself a
            # small leak when the id is guessable.
            return Response({'message': 'Not found.'}, status=404)
        return Response(ScanReportSerializer(booking.reports.all(), many=True).data)

    def post(self, request, pk):
        booking = self._booking(pk)
        if not _is_centre_staff(request.user, booking):
            return Response({'message': 'Not found.'}, status=404)

        # Any provider may share a document against a booking they own — a
        # hospital's discharge summary is the same object as a centre's scan
        # PDF, and gating on scan_id only ever meant "we shipped centres first".

        upload = request.FILES.get('file')
        if not upload:
            return Response({'message': 'A file is required.'}, status=400)

        err = _reject_file(upload)
        if err:
            return Response({'message': err}, status=400)

        report = ScanReport.objects.create(
            booking       = booking,
            file          = upload,
            original_name = (getattr(upload, 'name', '') or '')[:255],
            title       = (request.data.get('title') or '').strip()[:200],
            notes       = (request.data.get('notes') or '').strip(),
            uploaded_by = request.user,
        )

        # Tell the patient, off-thread. The report is already durably saved, so
        # a slow or failing Meta call must never fail this upload — the centre
        # would re-upload and we would store the file twice.
        _notify_report_ready_async(report)

        logger.info('Scan report %s uploaded for booking %s by user %s',
                    report.id, booking.id, request.user.id)
        return Response(ScanReportSerializer(report).data, status=201)


    def delete(self, request, pk, report_id):
        """Only the provider that published it may unpublish it — the
        wrong-file-uploaded case. A patient may read their own report but never
        remove it; it is the provider's record of what they issued."""
        booking = self._booking(pk)
        if not _is_centre_staff(request.user, booking):
            return Response({'message': 'Not found.'}, status=404)
        report = get_object_or_404(ScanReport, pk=report_id, booking=booking)
        report.file.delete(save=False)   # drop the blob too, not just the row
        report.delete()
        logger.info('Report %s deleted from booking %s by user %s',
                    report_id, booking.id, request.user.id)
        return Response(status=204)


class ScanReportDetailView(ScanReportListCreateView):
    """DELETE /api/bookings/<pk>/reports/<report_id>/ — and nothing else.

    A subclass purely so GET/POST on the detail URL 405 instead of hitting the
    list handlers, which take no report_id.
    """
    http_method_names = ['delete', 'options']


class ScanReportDownloadView(APIView):
    """GET /api/bookings/<pk>/reports/<report_id>/download/

    The ONLY route to the file. Ownership is re-checked here on every request,
    which is the whole point: the storage URL is never handed out, so a
    forwarded link is worthless without a session that passes _may_see_report.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, pk, report_id):
        from bookings.models import Booking
        booking = get_object_or_404(
            Booking.objects.select_related('user', 'hospital'), pk=pk)
        if not _may_see_report(request.user, booking):
            return Response({'message': 'Not found.'}, status=404)

        report = get_object_or_404(ScanReport, pk=report_id, booking=booking)
        try:
            fh = report.file.open('rb')
        except Exception:
            logger.exception('Scan report %s file could not be opened', report.id)
            return Response({'message': 'The report file is unavailable.'}, status=502)

        filename = report.original_name or (report.file.name or 'report').rsplit('/', 1)[-1]
        return FileResponse(fh, as_attachment=True, filename=filename)


class MyReportsView(APIView):
    """GET /api/bookings/reports/mine/ — every document shared with me.

    The profile-level view of the same rows the booking cards show. Filtering by
    `booking__user` is the whole ownership check: a report is only reachable
    here through a booking that is already the caller's, so there is no id to
    guess and nothing extra to authorise.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = (ScanReport.objects
              .filter(booking__user=request.user)
              .select_related('booking', 'booking__hospital', 'booking__doctor',
                              'booking__scan', 'uploaded_by')
              .order_by('-created'))
        return Response(ScanReportSerializer(qs, many=True).data)
