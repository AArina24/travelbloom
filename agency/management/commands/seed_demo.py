from datetime import date
from django.core.management.base import BaseCommand
from agency.models import Destination, Tour


class Command(BaseCommand):
    help = "Добавляет демонстрационные направления и туры, если каталог пуст."

    def handle(self, *args, **options):
        samples = [
            ("Франция", "Париж", 9.2, "Романтические выходные в Париже", 690),
            ("Япония", "Токио", 9.5, "Большое путешествие по Токио", 1150),
            ("Италия", "Рим", 9.1, "История и кухня Рима", 620),
            ("ОАЭ", "Дубай", 8.7, "Неделя в Дубае у Персидского залива", 860),
            ("Таиланд", "Бангкок", 9.0, "Бангкок и тропические острова", 650),
        ]
        for country, city, rating, title, price in samples:
            destination, _ = Destination.objects.get_or_create(country=country, city=city, defaults={"rating": rating})
            Tour.objects.get_or_create(
                destination=destination, title=title,
                defaults={"description": "Демонстрационное предложение TravelBloom.", "start_date": date(2027, 7, 10), "end_date": date(2027, 7, 17), "price": price},
            )
        self.stdout.write(self.style.SUCCESS("Демонстрационные туры добавлены."))
