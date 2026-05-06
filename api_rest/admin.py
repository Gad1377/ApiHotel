from django.contrib import admin
from django.utils.html import format_html
from .models import Restaurant, Table, TimeSlot, Booking


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    """Админка для ресторанов"""
    list_display = ['name', 'address', 'phone', 'created_at']
    search_fields = ['name', 'address']
    list_filter = ['created_at']
    ordering = ['name']

    def get_model_perms(self, request):

        perms = super().get_model_perms(request)
        self.verbose_name_plural = "🍽️ Рестораны"
        return perms


@admin.register(Table)
class TableAdmin(admin.ModelAdmin):
    """Админка для столиков"""
    list_display = ['table_number', 'restaurant', 'seats', 'status']
    list_filter = ['restaurant', 'status', 'seats']
    search_fields = ['table_number']
    list_editable = ['status']  # Можно менять статус прямо в списке
    ordering = ['restaurant', 'table_number']


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    """Админка для временных слотов"""
    list_display = ['date', 'start_time', 'end_time', 'table', 'is_booked', 'booking_info']
    list_filter = ['date', 'is_booked', 'table__restaurant']
    search_fields = ['table__table_number']
    readonly_fields = ['is_booked']
    ordering = ['-date', 'start_time']

    def booking_info(self, obj):
        """Показать информацию о брони, если есть"""
        if obj.is_booked and hasattr(obj, 'bookings'):
            booking = obj.bookings.first()
            if booking:
                return format_html(
                    '<span style="color:green">👤 {} ({} гостей)</span>',
                    booking.user.username,
                    booking.guests_count
                )
        return format_html('<span style="color:gray">— Свободен —</span>')

    booking_info.short_description = 'Бронь'


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    """Админка для бронирований"""
    list_display = ['id', 'user', 'restaurant_name', 'table_number', 'slot_datetime', 'guests_count', 'status',
                    'created_at']
    list_filter = ['status', 'time_slot__date', 'time_slot__table__restaurant']
    search_fields = ['user__username', 'special_request']
    readonly_fields = ['user', 'created_at', 'updated_at']
    actions = ['cancel_bookings', 'confirm_bookings']
    ordering = ['-created_at']

    def restaurant_name(self, obj):
        return obj.time_slot.table.restaurant.name

    restaurant_name.short_description = 'Ресторан'

    def table_number(self, obj):
        return obj.time_slot.table.table_number

    table_number.short_description = 'Столик'

    def slot_datetime(self, obj):
        return f"{obj.time_slot.date} {obj.time_slot.start_time}-{obj.time_slot.end_time}"

    slot_datetime.short_description = 'Время'

    @admin.action(description='Отменить выбранные брони')
    def cancel_bookings(self, request, queryset):
        """Массовая отмена броней"""
        updated = 0
        for booking in queryset.filter(status__in=['pending', 'confirmed']):
            booking.status = 'cancelled'
            booking.save()
            # Освобождаем слот
            booking.time_slot.is_booked = False
            booking.time_slot.save(update_fields=['is_booked'])
            updated += 1
        self.message_user(request, f"✅ Отменено броней: {updated}")

    @admin.action(description='Подтвердить выбранные брони')
    def confirm_bookings(self, request, queryset):
        """Массовое подтверждение броней"""
        count = queryset.filter(status='pending').update(status='confirmed')
        self.message_user(request, f"✅ Подтверждено броней: {count}")



