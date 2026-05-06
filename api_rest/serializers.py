from rest_framework import serializers
from .models import Restaurant, Table, TimeSlot, Booking


class RestaurantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Restaurant
        fields = ['id', 'name', 'address', 'phone', 'description', 'created_at']
        read_only_fields = ['id', 'created_at']


class TableSerializer(serializers.ModelSerializer):
    restaurant_name = serializers.CharField(source='restaurant.name', read_only=True)

    class Meta:
        model = Table
        fields = ['id', 'restaurant', 'restaurant_name', 'table_number', 'seats', 'status']
        read_only_fields = ['id']


class TimeSlotSerializer(serializers.ModelSerializer):
    table_number = serializers.CharField(source='table.table_number', read_only=True)
    seats = serializers.IntegerField(source='table.seats', read_only=True)

    class Meta:
        model = TimeSlot
        fields = ['id', 'table', 'table_number', 'seats', 'date', 'start_time', 'end_time', 'is_booked']
        read_only_fields = ['id', 'is_booked']


class BookingCreateSerializer(serializers.ModelSerializer):
    """создания брони"""

    class Meta:
        model = Booking
        fields = ['id', 'time_slot', 'guests_count', 'status', 'special_request']
        read_only_fields = ['id', 'status', 'user']

    def validate(self, data):
        time_slot = data.get('time_slot')
        guests_count = data.get('guests_count')


        if time_slot.is_booked:
            raise serializers.ValidationError({"time_slot": "Этот слот уже забронирован"})


        if guests_count > time_slot.table.seats:
            raise serializers.ValidationError({
                "guests_count": f"Столик вмещает максимум {time_slot.table.seats} гостей"
            })


        if time_slot.is_past():
            raise serializers.ValidationError({"time_slot": "Нельзя забронировать прошедшее время"})

        return data

    def create(self, validated_data):

        request = self.context.get('request')
        validated_data['user'] = request.user

        # Создаём бронь и помечаем слот как занятый
        booking = Booking.objects.create(**validated_data)
        booking.time_slot.is_booked = True
        booking.time_slot.save(update_fields=['is_booked'])

        return booking


class BookingListSerializer(serializers.ModelSerializer):
    """список броней """
    user_name = serializers.CharField(source='user.username', read_only=True)
    table_number = serializers.CharField(source='time_slot.table.table_number', read_only=True)
    restaurant_name = serializers.CharField(source='time_slot.table.restaurant.name', read_only=True)
    slot_date = serializers.DateField(source='time_slot.date', read_only=True)
    slot_start = serializers.TimeField(source='time_slot.start_time', read_only=True)
    slot_end = serializers.TimeField(source='time_slot.end_time', read_only=True)

    class Meta:
        model = Booking
        fields = [
            'id', 'user_name', 'restaurant_name', 'table_number',
            'slot_date', 'slot_start', 'slot_end', 'guests_count',
            'status', 'special_request', 'created_at'
        ]
        read_only_fields = fields


class BookingCancelSerializer(serializers.Serializer):
    """для отмены брони"""
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True)

    def validate(self, data):
        booking = self.context.get('booking')
        if booking and not booking.can_cancel():
            raise serializers.ValidationError(
                "Отмена возможна не позднее чем за 1 час до бронирования"
            )
        return data