from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .sessions import (
    SessionTokenRefreshSerializer, SessionListView, SessionRevokeView,
    SessionRevokeOthersView,
)
from .google_auth import (
    GoogleLoginView, GoogleLinkView,
    HospitalGoogleIdentitiesView, HospitalGoogleIdentityView,
)
from .auth_views import (
    CreateAdminView, RegisterView, LoginView, LogoutView,
    MeView, RequestOTPView, VerifyOTPView,
    AllUsersView, BlockUserView, DeleteUserView, ResetPasswordView,
    CheckMobileView,
    WhatsAppOptInView,
)

urlpatterns = [
    path('register/',             RegisterView.as_view()),
    path('login/',                LoginView.as_view()),
    path('logout/',               LogoutView.as_view()),
    path('token/refresh/',        TokenRefreshView.as_view(serializer_class=SessionTokenRefreshSerializer)),
    path('otp/request/',          RequestOTPView.as_view()),
    path('otp/verify/',           VerifyOTPView.as_view()),
    path('google/',               GoogleLoginView.as_view()),
    path('google/link/',          GoogleLinkView.as_view()),
    path('google/identities/',    HospitalGoogleIdentitiesView.as_view()),
    path('google/identities/<int:pk>/', HospitalGoogleIdentityView.as_view()),
    path('me/',                   MeView.as_view()),
    path('users/',                AllUsersView.as_view()),
    path('users/<int:pk>/block/', BlockUserView.as_view()),
    path('users/<int:pk>/',       DeleteUserView.as_view()),
    path('reset-password/',       ResetPasswordView.as_view()),
    path('create-admin/',         CreateAdminView.as_view()),
    path('check-mobile/',         CheckMobileView.as_view()),   # ← NEW
    path('me/whatsapp-opt-in/',   WhatsAppOptInView.as_view()),
    path('sessions/',                       SessionListView.as_view()),
    path('sessions/revoke-others/',         SessionRevokeOthersView.as_view()),
    path('sessions/<uuid:sid>/revoke/',     SessionRevokeView.as_view()),
]