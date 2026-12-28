from datetime import date
from io import BytesIO

from django.contrib.auth import get_user_model
from django.test import TestCase
from openpyxl import load_workbook

from agency.models import Destination, Tour

User = get_user_model()


class AdminReportTests(TestCase):
    # Создаём администратора, направление и тур для проверки отчёта.
    def setUp(self):
        self.admin = User.objects.create_superuser(username="report_admin", password="StrongPass2027!")
        self.destination = Destination.objects.create(city="Токио", country="Япония", rating=9.5)
        Tour.objects.create(
            destination=self.destination, title="Весна в Токио", start_date=date(2027, 3, 1),
            end_date=date(2027, 3, 8), price=900,
        )

    # Проверяем, что гость не может выгрузить отчёт.
    def test_guest_cannot_export_report(self):
        response = self.client.post("/admin/reports/", {"tables": ["tours"], "fields_tours": ["title"]})
        self.assertEqual(response.status_code, 302)

    # Проверяем состав и содержимое выбранного XLSX-отчёта.
    def test_report_contains_only_selected_tables_and_columns(self):
        self.client.force_login(self.admin)
        response = self.client.post("/admin/reports/", {
            "tables": ["tours"],
            "fields_tours": ["title", "price"],
            "fields_destinations": ["city"],
        })
        self.assertEqual(response.status_code, 200)
        workbook = load_workbook(BytesIO(response.content), read_only=True)
        self.assertEqual(workbook.sheetnames, ["Туры"])
        rows = list(workbook["Туры"].values)
        self.assertEqual(rows[0], ("Название", "Цена за человека"))
        self.assertEqual(rows[1], ("Весна в Токио", "900.00"))
        self.assertNotIn("Пароль", rows[0])
