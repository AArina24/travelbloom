import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="Destination", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Создано")),
            ("updated_at", models.DateTimeField(auto_now=True, verbose_name="Обновлено")),
            ("country", models.CharField(max_length=100, verbose_name="Страна")),
            ("city", models.CharField(max_length=100, verbose_name="Город")),
            ("rating", models.DecimalField(decimal_places=1, default=9.0, max_digits=3, verbose_name="Рейтинг")),
        ], options={"ordering": ["country", "city"], "verbose_name": "Направление", "verbose_name_plural": "Направления"}),
        migrations.CreateModel(name="Tour", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Создано")),
            ("updated_at", models.DateTimeField(auto_now=True, verbose_name="Обновлено")),
            ("title", models.CharField(max_length=200, verbose_name="Название")),
            ("description", models.TextField(blank=True, verbose_name="Описание")),
            ("start_date", models.DateField(verbose_name="Дата начала")),
            ("end_date", models.DateField(verbose_name="Дата окончания")),
            ("price", models.DecimalField(decimal_places=2, max_digits=10, verbose_name="Цена за человека")),
            ("destination", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="tours", to="agency.destination", verbose_name="Направление")),
        ], options={"ordering": ["start_date", "title"], "verbose_name": "Тур", "verbose_name_plural": "Туры"}),
        migrations.CreateModel(name="Booking", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Создано")),
            ("updated_at", models.DateTimeField(auto_now=True, verbose_name="Обновлено")),
            ("travelers", models.PositiveSmallIntegerField(verbose_name="Количество туристов")),
            ("status", models.CharField(choices=[("new", "Новая"), ("confirmed", "Подтверждена"), ("cancelled", "Отменена")], default="new", max_length=20, verbose_name="Статус")),
            ("customer", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="bookings", to=settings.AUTH_USER_MODEL, verbose_name="Клиент")),
            ("tour", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="bookings", to="agency.tour", verbose_name="Тур")),
        ], options={"ordering": ["-created_at"], "verbose_name": "Бронирование", "verbose_name_plural": "Бронирования"}),
        migrations.AddConstraint(model_name="destination", constraint=models.UniqueConstraint(fields=("country", "city"), name="unique_destination")),
        migrations.AddConstraint(model_name="destination", constraint=models.CheckConstraint(condition=models.Q(("rating__gte", 0), ("rating__lte", 10)), name="valid_destination_rating")),
        migrations.AddConstraint(model_name="tour", constraint=models.CheckConstraint(condition=models.Q(("price__gt", 0)), name="positive_tour_price")),
        migrations.AddConstraint(model_name="tour", constraint=models.CheckConstraint(condition=models.Q(("end_date__gte", models.F("start_date"))), name="valid_tour_dates")),
        migrations.AddConstraint(model_name="booking", constraint=models.CheckConstraint(condition=models.Q(("travelers__gte", 1)), name="positive_travelers")),
    ]
