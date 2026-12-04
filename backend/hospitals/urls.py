from django.urls import path
from .views import (
    HospitalListView,
    HospitalRegisterView,
    HospitalLoginView,
    HospitalDetailView,
    HospitalResetPasswordView,
    HospitalAdminListView,
    HospitalApproveView,
    HospitalAdminPasswordView,
    HospitalBookingSummaryView,   # NEW
    HospitalForceDeleteView,      # NEW
    HospitalPhotoView,            # NEW
    HospitalPhotoDeleteView,      # NEW
    HospitalPaymentDetailsView,   # NEW
    HospitalCapabilityView,       # NEW
    HospitalIncentiveView,
)
from .tv import TvScreenView, HospitalTvKeyView
from .desk_staff import HospitalStaffListView, HospitalStaffDetailView, HospitalStaffPinView, HospitalStaffEarningsView, HospitalStaffUnnamedView
 
urlpatterns = [
    path('',                           HospitalListView.as_view()),
    path('register/',                  HospitalRegisterView.as_view()),
    path('login/',                     HospitalLoginView.as_view()),
    path('reset-password/',            HospitalResetPasswordView.as_view()),
    path('admin/all/',                 HospitalAdminListView.as_view()),
    path('tv/<str:key>/',              TvScreenView.as_view()),
    path('<int:pk>/tv-key/',           HospitalTvKeyView.as_view()),
    path('<int:pk>/',                  HospitalDetailView.as_view()),
    path('<int:pk>/approve/',          HospitalApproveView.as_view()),
    path('<int:pk>/set-password/',     HospitalAdminPasswordView.as_view()),
    path('<int:pk>/booking-summary/',  HospitalBookingSummaryView.as_view()),  # NEW
    path('<int:pk>/force-delete/',     HospitalForceDeleteView.as_view()),     # NEW
    path('<int:pk>/photos/',               HospitalPhotoView.as_view()),        # NEW
    path('<int:pk>/photos/<int:photo_id>/', HospitalPhotoDeleteView.as_view()), # NEW
    path('<int:pk>/payment-details/',      HospitalPaymentDetailsView.as_view()), # NEW
    path('<int:pk>/capabilities/',         HospitalCapabilityView.as_view()),     # NEW
    path('<int:pk>/incentive/',            HospitalIncentiveView.as_view()),
    path('<int:pk>/staff/',                HospitalStaffListView.as_view()),
    path('<int:pk>/staff/unnamed/',        HospitalStaffUnnamedView.as_view()),
    path('<int:pk>/staff/<int:sid>/',      HospitalStaffDetailView.as_view()),
    path('<int:pk>/staff/<int:sid>/pin/',  HospitalStaffPinView.as_view()),
    path('<int:pk>/staff/me/',             HospitalStaffEarningsView.as_view()),
]