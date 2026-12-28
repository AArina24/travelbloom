from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class TimestampedModel(models.Model):
    """Общие даты создания и изменения для бизнес-записей."""

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Создано")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Обновлено")

    class Meta:
        abstract = True


class Destination(TimestampedModel):
    # Направление объединяет страну и город.
    country = models.CharField(max_length=100, verbose_name="Страна")
    city = models.CharField(max_length=100, verbose_name="Город")
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=9.0, verbose_name="Рейтинг")

    class Meta:
        ordering = ["country", "city"]
        constraints = [
            models.UniqueConstraint(fields=["country", "city"], name="unique_destination"),
            models.CheckConstraint(condition=models.Q(rating__gte=0, rating__lte=10), name="valid_destination_rating"),
        ]
        verbose_name = "Направление"
        verbose_name_plural = "Направления"

    def __str__(self):
        return f"{self.city}, {self.country}"


class Tour(TimestampedModel):
    # Каждый тур относится к одному направлению и задаёт доступный период поездки.
    destination = models.ForeignKey(Destination, on_delete=models.PROTECT, related_name="tours", verbose_name="Направление")
    title = models.CharField(max_length=200, verbose_name="Название")
    description = models.TextField(blank=True, verbose_name="Описание")
    start_date = models.DateField(verbose_name="Дата начала")
    end_date = models.DateField(verbose_name="Дата окончания")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена за человека")

    class Meta:
        ordering = ["start_date", "title"]
        constraints = [
            models.CheckConstraint(condition=models.Q(price__gt=0), name="positive_tour_price"),
            models.CheckConstraint(condition=models.Q(end_date__gte=models.F("start_date")), name="valid_tour_dates"),
        ]
        verbose_name = "Тур"
        verbose_name_plural = "Туры"

    def __str__(self):
        return f"{self.title} — {self.destination}"


class Hotel(TimestampedModel):
    # Отель доступен только для направления, с которым он связан.
    destination = models.ForeignKey(Destination, on_delete=models.PROTECT, related_name="hotels", verbose_name="Направление")
    name = models.CharField(max_length=120, verbose_name="Отель")
    nightly_rate = models.DecimalField(max_digits=8, decimal_places=2, verbose_name="Цена за ночь")
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=8.5, verbose_name="Рейтинг")

    class Meta:
        ordering = ["destination__city", "nightly_rate", "name"]
        constraints = [
            models.UniqueConstraint(fields=["destination", "name"], name="unique_hotel_per_destination"),
            models.CheckConstraint(condition=models.Q(nightly_rate__gt=0), name="positive_hotel_rate"),
            models.CheckConstraint(condition=models.Q(rating__gte=0, rating__lte=10), name="valid_hotel_rating"),
        ]
        verbose_name = "Отель"
        verbose_name_plural = "Отели"

    def __str__(self):
        return f"{self.name} — {self.destination.city}"


class Booking(TimestampedModel):
    STATUS_CHOICES = [("new", "Новая"), ("confirmed", "Подтверждена"), ("cancelled", "Отменена")]
    TRANSPORT_CHOICES = [
        ("none", "Без транспорта"),
        ("bus", "Автобус"),
        ("train", "Поезд"),
        ("plane", "Самолёт"),
    ]
    TRANSPORT_RATES = {
        "none": Decimal("0.00"),
        "bus": Decimal("70.00"),
        "train": Decimal("120.00"),
        "plane": Decimal("250.00"),
    }

    tour = models.ForeignKey(Tour, on_delete=models.PROTECT, related_name="bookings", verbose_name="Тур")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookings", verbose_name="Клиент")
    check_in_date = models.DateField(verbose_name="Дата начала поездки")
    nights = models.PositiveSmallIntegerField(default=0, verbose_name="Ночей в отеле")
    hotel = models.ForeignKey(
        Hotel, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="bookings", verbose_name="Отель",
    )
    transport = models.CharField(max_length=10, choices=TRANSPORT_CHOICES, default="none", verbose_name="Транспорт")
    travelers = models.PositiveSmallIntegerField(verbose_name="Количество туристов")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="new", verbose_name="Статус")

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(travelers__gte=1, travelers__lte=20), name="valid_travelers"),
            models.CheckConstraint(condition=models.Q(nights__gte=0, nights__lte=30), name="valid_booking_nights"),
        ]
        verbose_name = "Бронирование"
        verbose_name_plural = "Бронирования"

    def clean(self):
        super().clean()
        errors = {}
        if self.tour_id and self.check_in_date:
            tour = self.tour
            if not tour.start_date <= self.check_in_date <= tour.end_date:
                errors["check_in_date"] = "Дата должна входить в даты выбранного тура."
            elif self.nights and self.check_in_date + timedelta(days=self.nights) > tour.end_date:
                errors["nights"] = "Выберите меньше ночей, чтобы проживание завершилось в период тура."
        if self.hotel_id and self.tour_id and self.hotel.destination_id != self.tour.destination_id:
            errors["hotel"] = "Отель должен находиться в направлении выбранного тура."
        if self.hotel_id and self.nights < 1:
            errors["nights"] = "Для выбранного отеля укажите хотя бы одну ночь."
        if not self.hotel_id and self.nights:
            errors["hotel"] = "Выберите отель или установите количество ночей в 0."
        if errors:
            raise ValidationError(errors)

    @property
    def total_price(self):
        # Тур, гостиница и транспорт считаются на каждого путешественника.
        hotel_total = self.hotel.nightly_rate * self.nights if self.hotel_id else Decimal("0.00")
        transport_total = self.TRANSPORT_RATES.get(self.transport, Decimal("0.00"))
        return (self.tour.price + hotel_total + transport_total) * self.travelers

    def __str__(self):
        return f"Бронь #{self.pk} — {self.customer}"
