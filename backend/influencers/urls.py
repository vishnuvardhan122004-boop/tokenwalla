from django.urls import path
from .views import ApplyView, CheckCodeView, MeView, RegisterView

urlpatterns = [
    path('check-code/', CheckCodeView.as_view()),
    path('register/',   RegisterView.as_view()),
    path('apply/',      ApplyView.as_view()),
    path('me/',         MeView.as_view()),
]
