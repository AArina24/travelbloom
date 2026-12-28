from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.db import connection
from rest_framework.test import APIClient

from agency.models import Booking, Destination, Hotel, Tour

User = get_user_model()


class ViewAndBookingTests(TestCase):
    # Перед каждым тестом создаём пользователей, направление, отель и тур.
    def setUp(self):
        self.user = User.objects.create_user(username="traveler", password="StrongPass2027!")
        self.other = User.objects.create_user(username="other", password="StrongPass2027!")
        self.admin = User.objects.create_superuser(username="admin", password="StrongPass2027!")
        self.destination = Destination.objects.create(city="Рим", country="Италия", rating=9)
        self.hotel = Hotel.objects.create(destination=self.destination, name="Римский двор", nightly_rate=80)
        self.tour = Tour.objects.create(
            destination=self.destination, title="Рим весной", start_date=date(2027, 5, 1),
            end_date=date(2027, 5, 8), price=600,
        )

    # Проверяем, что при выключенном DEBUG неизвестный адрес показывает нашу страницу 404.
    @override_settings(DEBUG=False)
    def test_unknown_url_returns_custom_404(self):
        response = self.client.get("/missing-travelbloom-page/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Страница не найдена", status_code=404)

    # Проверяем доступ гостя, обычного пользователя и администратора к закрытым разделам.
    def test_guest_user_and_admin_access(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/bookings/create/").status_code, 302)
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        self.assertEqual(self.client.get("/").status_code, 200)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get("/admin/").status_code, 200)

    # Проверяем, что форма бронирования содержит дату, отель, ночи и транспорт.
    def test_booking_form_displays_date_hotel_nights_and_transport(self):
        self.client.force_login(self.user)
        response = self.client.get("/")
        self.assertContains(response, 'name="check_in_date"')
        self.assertContains(response, 'name="nights"')
        self.assertContains(response, "Римский двор")
        self.assertContains(response, "Без транспорта")

    # Проверяем создание и отмену брони, а также запрет отмены чужой заявки.
    def test_booking_full_cycle_and_owner_isolation(self):
        before = Booking.objects.count()
        self.client.force_login(self.user)
        response = self.client.post("/bookings/create/", {
            "tour": self.tour.pk, "check_in_date": "2027-05-02", "nights": 3,
            "hotel": self.hotel.pk, "transport": "train", "travelers": 2,
        })
        self.assertRedirects(response, "/")
        self.assertEqual(Booking.objects.count(), before + 1)
        booking = Booking.objects.get(customer=self.user)
        self.assertEqual(booking.total_price, 1920)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(f"/bookings/{booking.pk}/cancel/").status_code, 404)
        self.client.force_login(self.user)
        self.client.post(f"/bookings/{booking.pk}/cancel/")
        booking.refresh_from_db()
        self.assertEqual(booking.status, "cancelled")

    # Проверяем создание брони через API и доступ к ней только владельца или администратора.
    def test_api_booking_and_user_scoping(self):
        api = APIClient()
        self.assertEqual(api.post("/api/bookings/", {}, format="json").status_code, 401)
        api.force_authenticate(self.user)
        response = api.post("/api/bookings/", {
            "tour": self.tour.pk, "check_in_date": "2027-05-02", "nights": 2,
            "hotel": self.hotel.pk, "transport": "bus", "travelers": 1,
        }, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["total_price"], "830.00")
        booking_id = response.data["id"]
        api.force_authenticate(self.other)
        self.assertEqual(api.get(f"/api/bookings/{booking_id}/").status_code, 404)
        api.force_authenticate(self.admin)
        self.assertEqual(api.get(f"/api/bookings/{booking_id}/").status_code, 200)

    # Проверяем CRUD отелей через API и запрет изменений для обычного пользователя.
    def test_catalog_crud_requires_staff_for_changes(self):
        api = APIClient()
        self.assertEqual(api.get("/api/hotels/").status_code, 200)
        api.force_authenticate(self.user)
        denied = api.post("/api/hotels/", {
            "destination": self.destination.pk, "name": "Новый", "nightly_rate": "50",
        }, format="json")
        self.assertEqual(denied.status_code, 403)
        api.force_authenticate(self.admin)
        created = api.post("/api/hotels/", {
            "destination": self.destination.pk, "name": "Новый", "nightly_rate": "50",
        }, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        item_id = created.data["id"]
        self.assertEqual(api.patch(f"/api/hotels/{item_id}/", {"nightly_rate": "55"}, format="json").status_code, 200)
        self.assertEqual(api.delete(f"/api/hotels/{item_id}/").status_code, 204)

    # Проверяем обработку SQL-подобного поиска и экранирование HTML-кода.
    def test_search_sql_injection_and_xss_are_handled(self):
        api = APIClient()
        response = api.get("/api/tours/", {"q": "' OR 1=1 --"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)
        self.tour.title = '<script>alert("x")</script>'
        self.tour.save()
        html = self.client.get("/").content.decode()
        self.assertNotIn('<script>alert("x")</script>', html)
        self.assertIn("&lt;script&gt;", html)

    # Проверяем, что список туров не создаёт лишние запросы к базе для направлений.
    def test_tour_list_avoids_n_plus_one_destination_queries(self):
        for number in range(5):
            Tour.objects.create(
                destination=self.destination, title=f"Тур {number}", start_date=date(2027, 6, 1),
                end_date=date(2027, 6, 7), price=100,
            )
        api = APIClient()
        with CaptureQueriesContext(connection) as queries:
            response = api.get("/api/tours/")
        self.assertEqual(response.status_code, 200)
        self.assertLessEqual(len(queries), 3)
