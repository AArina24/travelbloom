from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase

from agency.forms import BookingForm, RegistrationForm
from agency.models import Destination, Hotel, Tour

User = get_user_model()


class FormTests(TestCase):
    # Создаём направления, тур и отели для проверки форм.
    def setUp(self):
        self.destination = Destination.objects.create(city="Рим", country="Италия", rating=9)
        self.other_destination = Destination.objects.create(city="Париж", country="Франция", rating=9)
        self.tour = Tour.objects.create(
            destination=self.destination, title="Неделя в Риме", start_date=date(2027, 5, 1),
            end_date=date(2027, 5, 8), price=500,
        )
        self.hotel = Hotel.objects.create(destination=self.destination, name="Римский двор", nightly_rate=80)
        self.other_hotel = Hotel.objects.create(destination=self.other_destination, name="Парижский дом", nightly_rate=90)

    # Собираем корректные данные бронирования для формы.
    def booking_data(self, **overrides):
        data = {
            "tour": self.tour.pk, "check_in_date": "2027-05-02", "nights": "3",
            "hotel": self.hotel.pk, "transport": "train", "travelers": "2",
        }
        data.update(overrides)
        return data

    # Проверяем, что форма бронирования принимает корректные данные.
    def test_booking_form_valid_data(self):
        form = BookingForm(self.booking_data())
        self.assertTrue(form.is_valid(), form.errors)

    # Проверяем ошибки формы при неверной дате, отеле и количестве.
    def test_booking_form_reports_invalid_dates_hotel_and_counts(self):
        cases = [
            ({"check_in_date": "2027-05-09"}, "check_in_date"),
            ({"hotel": self.other_hotel.pk}, "hotel"),
            ({"nights": "8"}, "nights"),
            ({"travelers": "0"}, "travelers"),
        ]
        for change, field in cases:
            form = BookingForm(self.booking_data(**change))
            with self.subTest(field=field):
                self.assertFalse(form.is_valid())
                self.assertIn(field, form.errors)

    # Проверяем корректные и некорректные данные регистрации.
    def test_registration_form_valid_and_invalid(self):
        good = RegistrationForm({
            "username": "new_traveler", "email": "new@example.com",
            "password1": "StrongPass2027!", "password2": "StrongPass2027!",
        })
        self.assertTrue(good.is_valid(), good.errors)
        bad = RegistrationForm({
            "username": "x", "email": "bad-email", "password1": "123", "password2": "456",
        })
        self.assertFalse(bad.is_valid())
        self.assertTrue({"email", "password1", "password2"} & set(bad.errors))

    # Проверяем успешный вход и отказ при неверном пароле.
    def test_login_form_accepts_user_and_rejects_wrong_password(self):
        User.objects.create_user(username="traveler", password="StrongPass2027!")
        self.assertEqual(self.client.post("/login/", {
            "username": "traveler", "password": "StrongPass2027!",
        }).status_code, 302)
        self.client.post("/logout/")
        response = self.client.post("/login/", {
            "username": "traveler", "password": "wrong-password",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Неверное имя пользователя или пароль.")
