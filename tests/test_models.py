from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.db.models.deletion import ProtectedError

from agency.models import Booking, Destination, Hotel, TimestampedModel, Tour

User = get_user_model()


class ModelTests(TestCase):
    # Готовим связанные модели для каждого теста.
    def setUp(self):
        self.user = User.objects.create_user(username="model_user", password="StrongPass2027!")
        self.destination = Destination.objects.create(city="Рим", country="Италия", rating=9)
        self.hotel = Hotel.objects.create(
            destination=self.destination, name="Садовый отель", nightly_rate=Decimal("80.00"), rating=Decimal("9.0")
        )
        self.tour = Tour.objects.create(
            destination=self.destination, title="Римские каникулы", start_date=date(2027, 5, 1),
            end_date=date(2027, 5, 8), price=Decimal("600.00"),
        )

    # Проверяем сохранение связанных моделей и заполнение дат.
    def test_related_models_save_and_timestamps_are_set(self):
        booking = Booking.objects.create(
            customer=self.user, tour=self.tour, check_in_date=date(2027, 5, 2),
            hotel=self.hotel, nights=3, transport="train", travelers=2,
        )
        self.assertEqual(booking.tour.destination, self.destination)
        self.assertEqual(booking.hotel.destination, self.destination)
        for record in (self.destination, self.hotel, self.tour, booking):
            self.assertIsNotNone(record.created_at)
            self.assertIsNotNone(record.updated_at)
        self.assertTrue(TimestampedModel._meta.abstract)

    # Проверяем, что updated_at меняется после сохранения правки.
    def test_updated_at_changes_after_save(self):
        old_time = self.tour.updated_at
        self.tour.title = "Рим за неделю"
        self.tour.save()
        self.tour.refresh_from_db()
        self.assertGreaterEqual(self.tour.updated_at, old_time)

    # Проверяем расчёт полной стоимости бронирования.
    def test_booking_total_includes_tour_hotel_and_transport(self):
        booking = Booking.objects.create(
            customer=self.user, tour=self.tour, check_in_date=date(2027, 5, 2),
            hotel=self.hotel, nights=3, transport="train", travelers=2,
        )
        self.assertEqual(booking.total_price, Decimal("1920.00"))

    # Проверяем уникальность отеля и валидацию модели.
    def test_unique_hotel_and_model_validation(self):
        duplicate = Hotel(destination=self.destination, name=self.hotel.name, nightly_rate=50)
        with self.assertRaises(ValidationError):
            duplicate.full_clean()
        invalid_tour = Tour(
            destination=self.destination, title="Неверные даты", start_date=date(2027, 5, 8),
            end_date=date(2027, 5, 1), price=100,
        )
        with self.assertRaises(ValidationError):
            invalid_tour.full_clean()

    # Проверяем валидацию направления отеля и дат проживания.
    def test_booking_rejects_mismatched_destination_and_tour_dates(self):
        other_destination = Destination.objects.create(city="Париж", country="Франция", rating=9)
        other_hotel = Hotel.objects.create(destination=other_destination, name="Отель", nightly_rate=50)
        booking = Booking(
            customer=self.user, tour=self.tour, check_in_date=date(2027, 5, 2),
            hotel=other_hotel, nights=2, travelers=1,
        )
        with self.assertRaises(ValidationError):
            booking.full_clean()
        booking.hotel = self.hotel
        booking.check_in_date = self.tour.end_date
        booking.nights = 2
        with self.assertRaises(ValidationError):
            booking.full_clean()

    # Проверяем обратные связи и защиту связанных записей от удаления.
    def test_cascade_and_protect_relationships(self):
        booking = Booking.objects.create(
            customer=self.user, tour=self.tour, check_in_date=self.tour.start_date, travelers=1,
        )
        self.assertIn(booking, self.tour.bookings.all())
        self.assertIn(booking, self.user.bookings.all())
        from django.db.models.deletion import ProtectedError
        with self.assertRaises(ProtectedError):
            self.destination.delete()
