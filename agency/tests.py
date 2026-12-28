from datetime import date
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.contrib.staticfiles import finders
from django.core.management import call_command
from django.test import Client, TestCase
from openpyxl import load_workbook
from rest_framework.test import APIClient

from .models import Booking, Destination, Hotel, TimestampedModel, Tour

User = get_user_model()


# Проверяем основные сценарии сайта и API на тестовой базе.
class TravelBloomTests(TestCase):
    # Создаём пользователей и основные объекты для тестовых сценариев.
    def setUp(self):
        self.user = User.objects.create_user(username="traveler", email="traveler@example.com", password="TravelPass2027!")
        self.other = User.objects.create_user(username="other", password="TravelPass2027!")
        self.staff = User.objects.create_superuser(username="staff", email="staff@example.com", password="TravelPass2027!")
        self.destination = Destination.objects.create(city="Париж", country="Франция", rating=9.2)
        self.hotel = Hotel.objects.create(destination=self.destination, name="Отель Париж", nightly_rate=85, rating=9)
        self.tour = Tour.objects.create(
            destination=self.destination, title="Париж весной", price=700,
            start_date=date(2027, 4, 1), end_date=date(2027, 4, 8),
        )

    # Проверяем явное сохранение всех предметных моделей и работу связей ForeignKey.
    def test_models_are_saved_and_foreign_keys_work(self):
        booking = Booking.objects.create(
            customer=self.user,
            tour=self.tour,
            check_in_date=self.tour.start_date,
            hotel=self.hotel,
            nights=2,
            travelers=2,
        )

        saved_models = [
            (Destination, self.destination),
            (Hotel, self.hotel),
            (Tour, self.tour),
            (Booking, booking),
        ]
        for model, instance in saved_models:
            with self.subTest(model=model.__name__):
                self.assertTrue(model.objects.filter(pk=instance.pk).exists())

        self.assertEqual(self.hotel.destination_id, self.destination.pk)
        self.assertEqual(self.tour.destination_id, self.destination.pk)
        self.assertEqual(booking.tour_id, self.tour.pk)
        self.assertEqual(booking.customer_id, self.user.pk)
        self.assertEqual(booking.hotel_id, self.hotel.pk)
        self.assertEqual(self.destination.tours.get(pk=self.tour.pk), self.tour)
        self.assertEqual(self.tour.bookings.get(pk=booking.pk), booking)

    # Проверяем заполнение дат у моделей и обновление updated_at при сохранении изменений.
    def test_model_timestamps_are_created_and_updated(self):
        booking = Booking.objects.create(
            customer=self.user,
            tour=self.tour,
            check_in_date=self.tour.start_date,
            travelers=1,
        )
        self.assertTrue(TimestampedModel._meta.abstract)

        timestamped_objects = [self.destination, self.hotel, self.tour, booking]
        for instance in timestamped_objects:
            with self.subTest(model=instance.__class__.__name__):
                self.assertIsNotNone(instance.created_at)
                self.assertIsNotNone(instance.updated_at)

        old_created_at = self.tour.created_at
        old_updated_at = self.tour.updated_at
        self.tour.title = "Обновлённый тур"
        self.tour.save()
        self.tour.refresh_from_db()
        self.assertEqual(self.tour.created_at, old_created_at)
        self.assertGreater(self.tour.updated_at, old_updated_at)

    # Проверяем уникальность и ограничения моделей через полную модельную валидацию.
    def test_model_validation_and_constraints(self):
        invalid_objects = [
            (
                "повтор направления",
                Destination(city="Париж", country="Франция", rating=9),
            ),
            (
                "недопустимый рейтинг направления",
                Destination(city="Рим", country="Италия", rating=10.1),
            ),
            (
                "повтор отеля в направлении",
                Hotel(destination=self.destination, name="Отель Париж", nightly_rate=90),
            ),
            (
                "нулевая цена отеля",
                Hotel(destination=self.destination, name="Другой отель", nightly_rate=0),
            ),
            (
                "нулевая цена тура",
                Tour(
                    destination=self.destination,
                    title="Тур без цены",
                    price=0,
                    start_date=date(2027, 4, 1),
                    end_date=date(2027, 4, 8),
                ),
            ),
            (
                "неверный период тура",
                Tour(
                    destination=self.destination,
                    title="Тур с неверными датами",
                    price=100,
                    start_date=date(2027, 4, 8),
                    end_date=date(2027, 4, 1),
                ),
            ),
            (
                "недопустимое количество туристов",
                Booking(
                    customer=self.user,
                    tour=self.tour,
                    check_in_date=self.tour.start_date,
                    travelers=0,
                ),
            ),
        ]

        for case_name, instance in invalid_objects:
            with self.subTest(case=case_name):
                with self.assertRaises(ValidationError):
                    instance.full_clean()

    # Проверяем публичные страницы, статические файлы и базовые даты моделей.
    def test_public_pages_and_assets(self):
        for url in ["/", "/login/", "/register/", "/api/tours/", "/api/destinations/", "/api/stats/", "/api/docs/"]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
        for asset in ["agency/css/site.css", "agency/js/site.js", "agency/images/hero.svg",
                      "agency/images/world.svg", "agency/images/paris.svg"]:
            self.assertIsNotNone(finders.find(asset))
        self.assertTrue(TimestampedModel._meta.abstract)
        self.assertIsNotNone(self.tour.created_at)
        self.assertIsNotNone(self.tour.updated_at)

    # Проверяем регистрацию, вход и хеширование пароля.
    def test_registration_login_and_password_hash(self):
        response = self.client.post("/register/", {
            "username": "new_user", "email": "new@example.com",
            "password1": "StrongTravel2027!", "password2": "StrongTravel2027!",
        })
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username="new_user")
        self.assertNotEqual(user.password, "StrongTravel2027!")
        self.assertTrue(user.check_password("StrongTravel2027!"))
        self.client.post("/logout/")
        self.assertEqual(self.client.post("/login/", {
            "username": "new_user", "password": "StrongTravel2027!",
        }).status_code, 302)

    # Проверяем регистрацию через API, JWT и авторизацию бронирования.
    def test_api_registration_and_jwt(self):
        api = APIClient()
        self.assertEqual(api.post("/api/register/", {
            "username": "api_user", "email": "api@example.com", "password": "StrongTravel2027!",
        }, format="json").status_code, 201)
        token = api.post("/api/token/", {"username": "api_user", "password": "StrongTravel2027!"}, format="json")
        self.assertEqual(token.status_code, 200)
        self.assertIn("access", token.data)
        self.assertEqual(api.post("/api/bookings/", {"tour": self.tour.pk, "travelers": 1}, format="json").status_code, 401)
        api.credentials(HTTP_AUTHORIZATION="Bearer " + token.data["access"])
        self.assertEqual(api.post("/api/bookings/", {"tour": self.tour.pk, "check_in_date": "2027-04-02", "nights": 3, "hotel": self.hotel.pk, "transport": "train", "travelers": 2}, format="json").status_code, 201)

    # Проверяем владельца брони и её отмену.
    def test_booking_ownership_and_cancellation(self):
        booking = Booking.objects.create(customer=self.user, tour=self.tour, travelers=2, check_in_date=self.tour.start_date)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(f"/bookings/{booking.pk}/cancel/").status_code, 404)
        api = APIClient()
        api.force_authenticate(self.other)
        self.assertEqual(api.get(f"/api/bookings/{booking.pk}/").status_code, 404)
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(f"/bookings/{booking.pk}/cancel/").status_code, 302)
        booking.refresh_from_db()
        self.assertEqual(booking.status, "cancelled")

    # Проверяем поиск, фильтрацию, сортировку и пагинацию туров.
    def test_search_filter_sort_and_pagination(self):
        response = self.client.get("/api/tours/", {"q": "Париж", "destination": self.destination.pk, "ordering": "price"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        self.assertIsNone(response.json()["next"])
        self.assertEqual(self.client.get("/", {"q": "' OR 1=1 --"}).status_code, 200)

    # Отменённые заявки не участвуют в статистике.
    def test_statistics_exclude_cancelled(self):
        Booking.objects.create(customer=self.user, tour=self.tour, travelers=1, check_in_date=self.tour.start_date, status="confirmed")
        Booking.objects.create(customer=self.other, tour=self.tour, travelers=1, check_in_date=self.tour.start_date, status="cancelled")
        data = self.client.get("/api/stats/").json()
        self.assertEqual(data["popularity"], [1])
        self.assertEqual(data["season_counts"], [1, 0, 0, 0])
        self.assertEqual(data["season_percent"], [100, 0, 0, 0])
        self.assertEqual(data["prices"], [700])

    # Проверяем выбранные таблицы XLSX и безопасные ячейки.
    def test_admin_export_multiple_tables_and_safe_cells(self):
        Destination.objects.create(city="=1+1", country="Тест", rating=8)
        self.assertEqual(self.client.get("/admin/reports/").status_code, 302)
        self.client.force_login(self.staff)
        response = self.client.post("/admin/reports/", {
            "tables": ["destinations", "users"],
            "fields_destinations": ["city"], "fields_users": ["username", "password"],
        })
        self.assertEqual(response.status_code, 200)
        workbook = load_workbook(BytesIO(response.content))
        self.assertEqual(workbook.sheetnames, ["Направления", "Пользователи"])
        self.assertIn("'=1+1", [cell.value for row in workbook["Направления"] for cell in row])
        self.assertNotIn("Пароль", [cell.value for cell in workbook["Пользователи"][1]])

    # Проверяем CSRF-защиту и экранирование HTML.
    def test_csrf_and_html_escaping(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post("/bookings/create/", {"tour": self.tour.pk, "travelers": 1}).status_code, 403)
        self.tour.title = '<script>alert("x")</script>'
        self.tour.save()
        html = self.client.get("/").content.decode()
        self.assertNotIn('<script>alert("x")</script>', html)
        self.assertIn("&lt;script&gt;", html)

    # Проверяем, что повторный запуск демоданных не создаёт дубликаты.
    def test_demo_seed_is_repeatable(self):
        call_command("seed_demo", verbosity=0)
        call_command("seed_showcase", password="Travel2027!", verbosity=0)
        first = (User.objects.count(), Booking.objects.count(), Tour.objects.count())
        call_command("seed_demo", verbosity=0)
        call_command("seed_showcase", password="Travel2027!", verbosity=0)
        self.assertEqual(first, (User.objects.count(), Booking.objects.count(), Tour.objects.count()))
