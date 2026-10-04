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
    CallNextView,
    CompleteBookingView,
    NoShowView,
    HoldBookingView,
    AllBookingsView,
    CancelBookingView,
    AbsenceRefundView,
    RescheduleBookingView,
    ScanQRView,
)
from .chat_views import (
    BookingMessageListCreateView,
    MyChatThreadsView,
)
from scans.views import (
    MyReportsView, ScanReportDetailView, ScanReportDownloadView,
    ScanReportListCreateView,
)

urlpatterns = [
    path('',                         AllBookingsView.as_view()),
    path('my/',                      MyBookingsView.as_view()),
    path('queue/<int:hospital_id>/', HospitalQueueView.as_view()),
    path('call/<int:pk>/',           CallNextView.as_view()),
    path('complete/<int:pk>/',       CompleteBookingView.as_view()),
    path('no-show/<int:pk>/',        NoShowView.as_view()),
    path('hold/<int:pk>/',           HoldBookingView.as_view()),
    path('cancel/<int:pk>/',         CancelBookingView.as_view()),
    path('absence-refund/<int:pk>/', AbsenceRefundView.as_view()),
    path('reschedule/<int:pk>/',     RescheduleBookingView.as_view()),

    # ── Shared documents (reports, prescriptions, discharge summaries) ────────
    # Nested under the booking because access is decided by the BOOKING's owner,
    # never by the report id alone. `reports/mine/` is listed first only for
    # readability — 'reports' never matches <int:pk> anyway.
    path('reports/mine/',                            MyReportsView.as_view()),
    path('<int:pk>/reports/',                        ScanReportListCreateView.as_view()),
    path('<int:pk>/reports/<int:report_id>/',        ScanReportDetailView.as_view()),
    path('<int:pk>/reports/<int:report_id>/download/', ScanReportDownloadView.as_view()),

    # ── Booking chat (patient ↔ hospital) ────────────────────────────────────
    # Nested under the booking for the same reason the reports routes are:
    # access is decided by the BOOKING's two parties, never by a message id.
    # `messages/threads/` is listed first only for readability — 'messages'
    # never matches <int:pk>.
    path('messages/threads/',        MyChatThreadsView.as_view()),
    path('<int:pk>/messages/',       BookingMessageListCreateView.as_view()),

    # ── QR Scanner endpoints ──────────────────────────────────────────────────
    # GET  /api/bookings/scan/<token>/  → look up booking info
    # POST /api/bookings/scan/<token>/  → mark booking as in_progress
    path('scan/<str:token>/',        ScanQRView.as_view()),
]