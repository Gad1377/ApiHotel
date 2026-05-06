from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RestaurantViewSet, TableViewSet, TimeSlotViewSet, BookingViewSet

router = DefaultRouter()
router.register(r'restaurants', RestaurantViewSet, basename='restaurant')
router.register(r'tables', TableViewSet, basename='table')
router.register(r'time-slots', TimeSlotViewSet, basename='timeslot')
router.register(r'bookings', BookingViewSet, basename='booking')

urlpatterns = [
    path('', include(router.urls)),
]