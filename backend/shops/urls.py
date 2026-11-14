from django.urls import path
from .views import (
    ShopRegisterView, ShopMeView, ShopBookingsView, ShopBookingDetailView, AdminShopListView, AdminShopReviewView,
)

urlpatterns = [
    path('register/',            ShopRegisterView.as_view()),
    path('me/',                  ShopMeView.as_view()),
    path('bookings/',            ShopBookingsView.as_view()),
    path('bookings/<int:pk>/',   ShopBookingDetailView.as_view()),
    path('list/',                AdminShopListView.as_view()),
    path('<int:pk>/review/',     AdminShopReviewView.as_view()),
]
