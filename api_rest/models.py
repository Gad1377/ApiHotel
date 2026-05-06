from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.conf import settings

class Restaurant(models.Model):
    """Ресторан"""
    name = models.CharField(max_length=255, verbose_name="Название ресторана")
    address = models.TextField(verbose_name="Адрес")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Телефон")
    description = models.TextField(blank=True, verbose_name="Описание")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Ресторан"
        verbose_name_plural = "Рестораны"

    def __str__(self):
        return self.name


class Table(models.Model):
    """Столик"""
    STATUS_CHOICES = [
        ('available', 'Свободен'),
        ('occupied', 'Занят'),
        ('maintenance', 'На обслуживании'),
    ]

    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.CASCADE,
        related_name='tables',
        verbose_name="Ресторан"
    )
    table_number = models.CharField(max_length=10, verbose_name="Номер столика")
    seats = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(20)],
        verbose_name="Количество мест"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='available',
        verbose_name="Статус"
    )

    class Meta:
        verbose_name = "Столик"
        verbose_name_plural = "Столики"
        unique_together = ['restaurant', 'table_number']
        ordering = ['table_number']

    def __str__(self):
        return f"Столик #{self.table_number} ({self.seats} мест)"


class TimeSlot(models.Model):
    """1 слот = 1 столик × 1 время"""

    table = models.ForeignKey(
        Table,
        on_delete=models.CASCADE,
        related_name='time_slots',
        verbose_name="Столик"
    )
    date = models.DateField(verbose_name="Дата")
    start_time = models.TimeField(verbose_name="Начало")
    end_time = models.TimeField(verbose_name="Конец")
    is_booked = models.BooleanField(default=False, verbose_name="Забронировано")

    class Meta:
        verbose_name = "Временной слот"
        verbose_name_plural = "Временные слоты"
        unique_together = ['table', 'date', 'start_time', 'end_time']
        ordering = ['date', 'start_time']
        indexes = [
            models.Index(fields=['date', 'is_booked']),
        ]

    def __str__(self):
        return f"{self.date} {self.start_time}-{self.end_time} | Столик {self.table.table_number}"

    def is_past(self):
        """Проверка завершения брони"""
        slot_datetime = timezone.make_aware(
            timezone.datetime.combine(self.date, self.start_time)
        )
        return timezone.now() > slot_datetime


class Booking(models.Model):
    """бронирование"""
    STATUS_CHOICES = [
        ('pending', 'Ожидает'),
        ('confirmed', 'Подтверждено'),
        ('cancelled', 'Отменено'),
        ('completed', 'Завершено'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='restaurant_bookings',
        verbose_name="Пользователь"
    )
    time_slot = models.ForeignKey(
        TimeSlot,
        on_delete=models.CASCADE,
        related_name='bookings',
        verbose_name="Временной слот"
    )
    guests_count = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="Количество гостей"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='confirmed',
        verbose_name="Статус брони"
    )
    special_request = models.TextField(blank=True, verbose_name="Особые пожелания")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Бронирование"
        verbose_name_plural = "Бронирования"
        ordering = ['-created_at']

    def __str__(self):
        return f"Бронь #{self.id} | {self.user.username} | {self.time_slot}"

    def can_cancel(self):
        """Можно ли отменить бронь (не позднее чем за 1 час)"""
        slot_datetime = timezone.make_aware(
            timezone.datetime.combine(self.time_slot.date, self.time_slot.start_time)
        )
        return timezone.now() < slot_datetime - timezone.timedelta(hours=1)



