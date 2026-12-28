from datetime import date

from django.core.management.base import BaseCommand

from agency.models import Destination, Hotel, Tour

# Повторный запуск сохраняет существующие записи.
DESTINATIONS = [
    ("Франция", "Париж", 9.2),
    ("Япония", "Токио", 9.5),
    ("Италия", "Рим", 9.1),
    ("ОАЭ", "Дубай", 8.7),
    ("Таиланд", "Бангкок", 9.0),
]

# Дополнительные туры нужны для примера сезонной статистики.
TOURS = [
    ("Париж", "Романтические выходные в Париже", "Прогулки по Сене, Лувр и вечерний Монмартр.", "2027-07-10", "2027-07-17", 690),
    ("Токио", "Большое путешествие по Токио", "Современные кварталы, храмы Асакусы и вид на город.", "2027-07-10", "2027-07-17", 1150),
    ("Рим", "История и кухня Рима", "Колизей, римские площади и прогулки по Трастевере.", "2027-07-10", "2027-07-17", 620),
    ("Дубай", "Неделя в Дубае у Персидского залива", "Набережная, Бурдж-Халифа и поездка в пустыню.", "2027-07-10", "2027-07-17", 860),
    ("Бангкок", "Бангкок и тропические острова", "Дворцы, речные рынки и отдых у моря.", "2027-07-10", "2027-07-17", 650),
    ("Париж", "Весна на Монмартре", "Цветущие сады и галереи на севере Парижа.", "2027-04-12", "2027-04-18", 740),
    ("Рим", "Римские каникулы", "Исторический центр и прогулка по вилле Боргезе.", "2027-05-15", "2027-05-21", 680),
    ("Токио", "Сакура в Токио", "Сады, чайные улицы и весенние парки.", "2027-03-20", "2027-03-28", 1290),
    ("Дубай", "Зимний Дубай", "Пляжи, старый город и вечерний рынок.", "2027-12-05", "2027-12-12", 930),
    ("Бангкок", "Зимний Бангкок", "Храмы у реки и прогулки по старому городу.", "2028-01-15", "2028-01-22", 710),
    ("Париж", "Осень у Сены", "Музеи, набережные и уютные кварталы.", "2027-10-09", "2027-10-15", 710),
    ("Токио", "Осенние сады Токио", "Парки, местная кухня и осенние пейзажи.", "2027-11-06", "2027-11-14", 1180),
]


class Command(BaseCommand):
    help = "Добавляет демонстрационный каталог без удаления существующих записей."

    def handle(self, *args, **options):
        destinations = {}
        for country, city, rating in DESTINATIONS:
            destination, _ = Destination.objects.get_or_create(
                country=country, city=city, defaults={"rating": rating}
            )
            destinations[city] = destination
        for city, destination in destinations.items():
            for name, nightly_rate, rating in [
                ("Городской уют", 45, 8.3), ("Цветущий бутик", 85, 9.0), ("Садовый отель", 150, 9.4),
            ]:
                Hotel.objects.get_or_create(
                    destination=destination, name=name,
                    defaults={"nightly_rate": nightly_rate, "rating": rating},
                )
        created_count = 0
        for city, title, description, start, end, price in TOURS:
            tour, created = Tour.objects.get_or_create(
                destination=destinations[city], title=title,
                defaults={"description": description, "start_date": date.fromisoformat(start),
                          "end_date": date.fromisoformat(end), "price": price},
            )
            if created:
                created_count += 1
            elif tour.description == "Демонстрационное предложение TravelBloom.":
                # Заменяем только старое демонстрационное описание.
                tour.description = description
                tour.save(update_fields=["description", "updated_at"])
        self.stdout.write(self.style.SUCCESS(f"Каталог готов. Добавлено туров: {created_count}."))
