from django.urls import path
from .views import (
    CreateOrderView, VerifyPaymentView, AdminReportsView, AdminCallNoteView, AdminCalledView, BookingReceiptView,
    PendingPayoutsView, MarkPayoutPaidView, DailyOpsSummaryView, PaidNoTokenView,
    BookPaidNoTokenView, MarkPaidNoTokenDoneView, RefundsOwedView, RefundsOwedDoneView, RazorpayWebhookView,
    PassView, RedeemPassView, LiveQueueCreateOrderView,
    PendingIncentivesView, MarkIncentivesPaidView, IncentiveDetailView, ReassignIncentiveView,
    IncentiveLeaderboardView,
)

urlpatterns = [
    path('create-order/',       CreateOrderView.as_view()),
    path('verify/',             VerifyPaymentView.as_view()),
    path('reports/',            AdminReportsView.as_view()),
    # Admin's note from calling a patient (ROADMAP 95). Additive, admin-only.
    path('reports/<int:pk>/note/', AdminCallNoteView.as_view()),
    path('reports/<int:pk>/called/', AdminCalledView.as_view()),
    path('receipt/<int:pk>/',   BookingReceiptView.as_view()),
    # The Appointment Pass. Both additive — an installed app build that
    # doesn't know about them keeps paying the service fee per booking.
    path('pass/',               PassView.as_view()),
    path('pass/redeem/',        RedeemPassView.as_view()),
    # The paid live queue (ROADMAP 104, slice 2). Additive; the app calls it from slice 3.
    path('live-queue/create-order/', LiveQueueCreateOrderView.as_view()),
    path('payouts/pending/',    PendingPayoutsView.as_view()),
    path('payouts/mark-paid/',  MarkPayoutPaidView.as_view()),
    # Staff incentive (ROADMAP 60): admin-only, manual like the doctor payouts.
    path('incentives/pending/',   PendingIncentivesView.as_view()),
    path('incentives/mark-paid/', MarkIncentivesPaidView.as_view()),
    path('incentives/detail/',    IncentiveDetailView.as_view()),
    path('incentives/reassign/',  ReassignIncentiveView.as_view()),
    path('incentives/leaderboard/', IncentiveLeaderboardView.as_view()),
    # Additive, admin-only, read-only. The mobile app never calls this, so it
    # carries no API-contract risk.
    path('daily-summary/',      DailyOpsSummaryView.as_view()),
    path('paid-no-token/',      PaidNoTokenView.as_view()),
    # Admin-only, web-only (ROADMAP 76c): make the token for one of those payments.
    path('paid-no-token/book/', BookPaidNoTokenView.as_view()),
    path('paid-no-token/done/', MarkPaidNoTokenDoneView.as_view()),
    # Admin-only: refunds Razorpay refused that patients were promised.
    path('refunds-owed/',       RefundsOwedView.as_view()),
    path('refunds-owed/done/',  RefundsOwedDoneView.as_view()),
    # Called by Razorpay, signed (ROADMAP 76e). Never by the website or the app.
    path('razorpay-webhook/',   RazorpayWebhookView.as_view()),
]
