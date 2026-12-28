from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase

from .models import Booking, Destination, Tour

User = get_user_model()


class AdminDashboardTests(TestCase):
    # Создаём администратора, клиента, тур и бронь для тестов панели.
    def setUp(self):
        # Вход в тестах выполняется через force_login.
        self.manager = User.objects.create_superuser(username="manager", email="manager@example.com", password=None)
        self.customer = User.objects.create_user(username="traveler", email="traveler@example.com")
        self.destination = Destination.objects.create(city="Париж", country="Франция", rating=9)
        self.tour = Tour.objects.create(
            destination=self.destination, title="Париж", price=100,
            start_date=date(2027, 4, 1), end_date=date(2027, 4, 5),
        )
        self.booking = Booking.objects.create(customer=self.customer, tour=self.tour, travelers=2, check_in_date=self.tour.start_date)

    # Проверяем содержимое админ-панели и доступ администратора.
    def test_dashboard_and_user_management(self):
        self.client.force_login(self.manager)
        response = self.client.get("/admin/")
        self.assertContains(response, "Обзор агентства")
        self.assertContains(response, "Последние регистрации")
        self.assertContains(response, "traveler@example.com")
        self.assertContains(response, "Последние бронирования")
        self.assertContains(response, "Отчёт XLSX")
        self.assertEqual(self.client.get("/admin/auth/user/").status_code, 200)
        self.assertEqual(self.client.get("/admin/reports/").status_code, 200)

    # Проверяем ограничения сотрудника с частичным разрешением.
    def test_staff_only_sees_and_exports_permitted_tables(self):
        staff = User.objects.create_user(username="staff", is_staff=True)
        staff.user_permissions.add(Permission.objects.get(codename="view_destination"))
        self.client.force_login(staff)
        dashboard = self.client.get("/admin/")
        self.assertContains(dashboard, "Направления")
        self.assertNotContains(dashboard, "traveler@example.com")
        self.assertNotContains(dashboard, "Последние регистрации")
        report = self.client.get("/admin/reports/")
        self.assertNotContains(report, 'value="users"')
        self.assertEqual(self.client.post("/admin/reports/", {
            "tables": ["users"], "fields_users": ["username"],
        }).status_code, 403)

    # Проверяем запрет отчёта для сотрудника без разрешения.
    def test_staff_without_permissions_cannot_export(self):
        staff = User.objects.create_user(username="staff", is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.get("/admin/reports/").status_code, 403)
