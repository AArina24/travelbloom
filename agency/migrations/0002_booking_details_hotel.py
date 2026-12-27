from django.db import migrations, models
import django.db.models.deletion


def copy_tour_start_date(apps, schema_editor):
    Booking = apps.get_model("agency", "Booking")
    database = schema_editor.connection.alias
    for booking in Booking.objects.using(database).select_related("tour").iterator():
        Booking.objects.using(database).filter(pk=booking.pk).update(check_in_date=booking.tour.start_date)


class Migration(migrations.Migration):
    dependencies = [
        ("agency", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Hotel",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Создано")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="Обновлено")),
                ("name", models.CharField(max_length=120, verbose_name="Отель")),
                ("nightly_rate", models.DecimalField(decimal_places=2, max_digits=8, verbose_name="Цена за ночь")),
                ("rating", models.DecimalField(decimal_places=1, default=8.5, max_digits=3, verbose_name="Рейтинг")),
                ("destination", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="hotels", to="agency.destination", verbose_name="Направление")),
            ],
            options={
                "verbose_name": "Отель",
                "verbose_name_plural": "Отели",
                "ordering": ["destination__city", "nightly_rate", "name"],
            },
        ),
        migrations.AddField(
            model_name="booking",
            name="check_in_date",
            field=models.DateField(null=True, verbose_name="Дата начала поездки"),
        ),
        migrations.AddField(
            model_name="booking",
            name="nights",
            field=models.PositiveSmallIntegerField(default=0, verbose_name="Ночей в отеле"),
        ),
        migrations.AddField(
            model_name="booking",
            name="hotel",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="bookings", to="agency.hotel", verbose_name="Отель"),
        ),
        migrations.AddField(
            model_name="booking",
            name="transport",
            field=models.CharField(choices=[("none", "Без транспорта"), ("bus", "Автобус"), ("train", "Поезд"), ("plane", "Самолёт")], default="none", max_length=10, verbose_name="Транспорт"),
        ),
        migrations.RunPython(copy_tour_start_date, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="booking",
            name="check_in_date",
            field=models.DateField(verbose_name="Дата начала поездки"),
        ),
        migrations.AddConstraint(
            model_name="hotel",
            constraint=models.UniqueConstraint(fields=("destination", "name"), name="unique_hotel_per_destination"),
        ),
        migrations.AddConstraint(
            model_name="hotel",
            constraint=models.CheckConstraint(condition=models.Q(("nightly_rate__gt", 0)), name="positive_hotel_rate"),
        ),
        migrations.AddConstraint(
            model_name="hotel",
            constraint=models.CheckConstraint(condition=models.Q(("rating__gte", 0), ("rating__lte", 10)), name="valid_hotel_rating"),
        ),
        migrations.AddConstraint(
            model_name="booking",
            constraint=models.CheckConstraint(condition=models.Q(("travelers__gte", 1), ("travelers__lte", 20)), name="valid_travelers"),
        ),
        migrations.AddConstraint(
            model_name="booking",
            constraint=models.CheckConstraint(condition=models.Q(("nights__gte", 0), ("nights__lte", 30)), name="valid_booking_nights"),
        ),
    ]
