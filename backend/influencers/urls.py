from django.urls import path
from .views import (AdminListView, AdminMarkPaidView, AdminPayoutsView, AdminReviewView,
                    ApplyView, ChangeCodeView, CheckCodeView, MeView, RegisterView)

urlpatterns = [
    path('check-code/', CheckCodeView.as_view()),
    path('register/',   RegisterView.as_view()),
    path('apply/',      ApplyView.as_view()),
    path('me/',         MeView.as_view()),
    path('me/code/',    ChangeCodeView.as_view()),
    path('list/',       AdminListView.as_view()),
    path('<int:pk>/review/', AdminReviewView.as_view()),
    path('payouts/',    AdminPayoutsView.as_view()),
    path('payouts/mark-paid/', AdminMarkPaidView.as_view()),
]
