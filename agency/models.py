from django.conf import settings
from django.db import models


class TimestampedModel(models.Model):
    """Общие даты создания и изменения для бизнес-записей."""

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Создано")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Обновлено")

    class Meta:
        abstract = True


# Направление объединяет страну и город.
class Destination(TimestampedModel):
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


# Каждый тур относится к одному направлению.
class Tour(TimestampedModel):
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


# Бронь связывает пользователя с выбранным туром.
class Booking(TimestampedModel):
    STATUS_CHOICES = [("new", "Новая"), ("confirmed", "Подтверждена"), ("cancelled", "Отменена")]
    tour = models.ForeignKey(Tour, on_delete=models.PROTECT, related_name="bookings", verbose_name="Тур")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookings", verbose_name="Клиент")
    travelers = models.PositiveSmallIntegerField(verbose_name="Количество туристов")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="new", verbose_name="Статус")

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.CheckConstraint(condition=models.Q(travelers__gte=1), name="positive_travelers")]
        verbose_name = "Бронирование"
        verbose_name_plural = "Бронирования"

    @property
    def total_price(self):
        return self.tour.price * self.travelers

    def __str__(self):
        return f"Бронь #{self.pk} — {self.customer}"
