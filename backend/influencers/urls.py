from django.urls import path
from .views import CheckCodeView

urlpatterns = [
    path('check-code/', CheckCodeView.as_view()),
]
