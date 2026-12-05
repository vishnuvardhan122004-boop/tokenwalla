# backend/bookings/urls.py
# ─────────────────────────────────────────────────────────────────────────────
# Drop-in replacement for your existing bookings/urls.py
# Key fix: ScanQRView needs separate URL entries for GET (lookup) and POST
# (mark attended) — both use the same <str:token> path parameter.
# ─────────────────────────────────────────────────────────────────────────────

from django.urls import path
from .views import (
    MyBookingsView,
    HospitalQueueView,
    HospitalHistoryView,
    CallNextView,
    CompleteBookingView,
    HandledByView,
    NoShowView,
    DeskRemoveView,
    HoldBookingView,
    AllBookingsView,
    CancelBookingView,
    AbsenceRefundView,
    RescheduleBookingView,
    StaffRescheduleView,
    ScanQRView,
    WalkInBookingView,
    SelfCheckinInfoView, SelfCheckinView, QueueLiveView,
)
from scans.views import (
    MyReportsView, ScanReportDetailView, ScanReportDownloadView,
    ScanReportListCreateView,
)

urlpatterns = [
    path('',                         AllBookingsView.as_view()),
    path('my/',                      MyBookingsView.as_view()),
    path('queue/<int:hospital_id>/', HospitalQueueView.as_view()),
    path('history/<int:hospital_id>/', HospitalHistoryView.as_view()),
    path('call/<int:pk>/',           CallNextView.as_view()),
    path('walk-in/',                 WalkInBookingView.as_view()),
    path('self-checkin/',            SelfCheckinView.as_view()),
    path('self-checkin/<int:hospital_id>/', SelfCheckinInfoView.as_view()),
    path('live/<str:key>/',          QueueLiveView.as_view()),
    path('complete/<int:pk>/',       CompleteBookingView.as_view()),
    path('handled-by/<int:pk>/',     HandledByView.as_view()),
    path('no-show/<int:pk>/',        NoShowView.as_view()),
    path('remove/<int:pk>/',         DeskRemoveView.as_view()),
    path('hold/<int:pk>/',           HoldBookingView.as_view()),
    path('cancel/<int:pk>/',         CancelBookingView.as_view()),
    path('absence-refund/<int:pk>/', AbsenceRefundView.as_view()),
    path('reschedule/<int:pk>/',     RescheduleBookingView.as_view()),
    path('staff-reschedule/<int:pk>/', StaffRescheduleView.as_view()),

    # ── Shared documents (reports, prescriptions, discharge summaries) ────────
    # Nested under the booking because access is decided by the BOOKING's owner,
    # never by the report id alone. `reports/mine/` is listed first only for
    # readability — 'reports' never matches <int:pk> anyway.
    path('reports/mine/',                            MyReportsView.as_view()),
    path('<int:pk>/reports/',                        ScanReportListCreateView.as_view()),
    path('<int:pk>/reports/<int:report_id>/',        ScanReportDetailView.as_view()),
    path('<int:pk>/reports/<int:report_id>/download/', ScanReportDownloadView.as_view()),

    # ── QR Scanner endpoints ──────────────────────────────────────────────────
    # GET  /api/bookings/scan/<token>/  → look up booking info
    # POST /api/bookings/scan/<token>/  → mark booking as in_progress
    path('scan/<str:token>/',        ScanQRView.as_view()),
]