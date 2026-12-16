from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from agency.models import Booking, Tour

User = get_user_model()

# Example identities use reserved domains and never receive staff privileges.
EXAMPLES = [
    ("demo_anna", "Анна", [
        ("Весна на Монмартре", 2, "confirmed"),
        ("История и кухня Рима", 1, "new"),
    ]),
    ("demo_mikhail", "Михаил", [
        ("Сакура в Токио", 1, "confirmed"),
        ("Зимний Дубай", 3, "new"),
    ]),
    ("demo_daria", "Дарья", [
        ("Зимний Бангкок", 2, "confirmed"),
        ("Осень у Сены", 2, "new"),
    ]),
]


class Command(BaseCommand):
    help = "Создаёт учебные аккаунты и заявки. Запускается вручную только для демонстрации."

    def add_arguments(self, parser):
        parser.add_argument("--password", required=True, help="Пароль учебных аккаунтов")

    @transaction.atomic
    def handle(self, *args, **options):
        password = options["password"]
        try:
            validate_password(password)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from error
        titles = [title for _, _, bookings in EXAMPLES for title, _, _ in bookings]
        tours = {tour.title: tour for tour in Tour.objects.filter(title__in=titles).order_by("pk")}
        missing = set(titles) - set(tours)
        if missing:
            raise CommandError("Сначала выполните seed_demo. Не найдены туры: " + ", ".join(sorted(missing)))
        accounts = []
        booking_count = 0
        for username, first_name, bookings in EXAMPLES:
            email = f"{username}@example.com"
            user, created = User.objects.get_or_create(
                username=username, defaults={"email": email, "first_name": first_name}
            )
            # Never change an existing unrelated account or grant it permissions.
            if user.email != email or user.is_staff or user.is_superuser:
                raise CommandError(f"Имя {username} занято другой учётной записью.")
            if created:
                user.set_password(password)
                user.save(update_fields=["password"])
                accounts.append(username)
            elif not user.check_password(password):
                raise CommandError(f"У {username} уже другой пароль. Учётная запись не изменена.")
            for title, travelers, status in bookings:
                _, created = Booking.objects.get_or_create(
                    customer=user, tour=tours[title], defaults={"travelers": travelers, "status": status}
                )
                booking_count += int(created)
        self.stdout.write(self.style.SUCCESS(
            f"Новых аккаунтов: {len(accounts)}. Новых бронирований: {booking_count}."
        ))
