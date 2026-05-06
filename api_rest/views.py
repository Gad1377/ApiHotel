from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from django.db.models import Q
from .models import Restaurant, Table, TimeSlot, Booking
from .serializers import (
    RestaurantSerializer, TableSerializer, TimeSlotSerializer,
    BookingCreateSerializer, BookingListSerializer, BookingCancelSerializer
)


class RestaurantViewSet(viewsets.ModelViewSet):
    """ViewSet для ресторанов """
    queryset = Restaurant.objects.all()
    serializer_class = RestaurantSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticatedOrReadOnly()]


class TableViewSet(viewsets.ModelViewSet):
    """ViewSet для столиков"""
    serializer_class = TableSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        queryset = Table.objects.all()
        restaurant_id = self.request.query_params.get('restaurant')
        if restaurant_id:
            queryset = queryset.filter(restaurant_id=restaurant_id)
        return queryset

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticatedOrReadOnly()]


class TimeSlotViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet для просмотра доступных слотов"""
    serializer_class = TimeSlotSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = TimeSlot.objects.filter(is_booked=False)

        # Фильтры
        restaurant_id = self.request.query_params.get('restaurant')
        date = self.request.query_params.get('date')
        guests = self.request.query_params.get('guests')

        if restaurant_id:
            queryset = queryset.filter(table__restaurant_id=restaurant_id)
        if date:
            queryset = queryset.filter(date=date)
        if guests:
            queryset = queryset.filter(table__seats__gte=guests)

        # Показывать только будущие слоты
        now = timezone.now()
        queryset = queryset.filter(
            Q(date__gt=now.date()) |
            Q(date=now.date(), start_time__gt=now.time())
        )

        return queryset.select_related('table__restaurant')




class BookingViewSet(viewsets.ModelViewSet):
    """ViewSet для бронирований"""
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Booking.objects.all()
        return Booking.objects.filter(user=user)

    def get_serializer_class(self):
        if self.action == 'create':
            return BookingCreateSerializer
        if self.action == 'cancel':
            return BookingCancelSerializer
        return BookingListSerializer



    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Отмена бронирования пользователем"""
        booking = self.get_object()

        # Проверка прав: только владелец или админ
        if booking.user != request.user and not request.user.is_staff:
            return Response(
                {"detail": "Нет прав для отмены этой брони"},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = BookingCancelSerializer(
            data=request.data,
            context={'booking': booking}
        )
        serializer.is_valid(raise_exception=True)

        # Отменяем бронь
        booking.status = 'cancelled'
        booking.save()

        # Освобождаем слот
        booking.time_slot.is_booked = False
        booking.time_slot.save(update_fields=['is_booked'])

        return Response(
            {"message": "Бронирование отменено", "booking_id": booking.id},
            status=status.HTTP_200_OK
        )

    @action(detail=False, methods=['get'])
    def my_bookings(self, request):
        """Мои  бронирования"""
        bookings = Booking.objects.filter(
            user=request.user,
            status__in=['pending', 'confirmed']
        ).select_related('time_slot__table__restaurant')

        page = self.paginate_queryset(bookings)
        if page is not None:
            serializer = BookingListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = BookingListSerializer(bookings, many=True)
        return Response(serializer.data)