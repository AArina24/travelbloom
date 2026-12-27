from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import BookingForm, RegistrationForm
from .models import Booking, Destination, Hotel, Tour


# Для новых направлений фотография необязательна.
CITY_PHOTOS = {
    "Париж": "paris", "Рим": "rome", "Дубай": "dubai",
    "Бангкок": "bangkok", "Токио": "tokyo",
}
TOUR_PHOTOS = {
    "Сакура в Токио": "sakura",
    "Весна на Монмартре": "paris-park",
    "Римские каникулы": "rome-evening",
}


# Собираем каталог с учётом поиска и фильтров.
def home(request):
    tours = Tour.objects.select_related("destination").all()
    query = request.GET.get("q", "").strip()
    destination_id = request.GET.get("destination", "").strip()
    ordering = request.GET.get("ordering", "start_date")
    if query:
        tours = tours.filter(
            Q(title__icontains=query) | Q(description__icontains=query)
            | Q(destination__city__icontains=query) | Q(destination__country__icontains=query)
        )
    if destination_id.isdigit():
        tours = tours.filter(destination_id=destination_id)
    if ordering not in {"price", "-price", "start_date", "-start_date", "title"}:
        ordering = "start_date"
    tours = tours.order_by(ordering)
    hotels_by_destination = {}
    for hotel in Hotel.objects.select_related("destination").order_by("nightly_rate", "name"):
        hotels_by_destination.setdefault(hotel.destination_id, []).append(hotel)

    cards = []
    for tour in tours:
        photo = TOUR_PHOTOS.get(tour.title) or CITY_PHOTOS.get(tour.destination.city)
        cards.append({
            "tour": tour,
            "photo": f"agency/images/photos/{photo}.webp" if photo else None,
            "hotels": hotels_by_destination.get(tour.destination_id, []),
        })
    # Калькулятор использует весь каталог, даже если включён фильтр.
    calculator_tours = Tour.objects.select_related("destination").order_by("start_date", "title")
    return render(request, "agency/index.html", {
        "cards": cards, "query": query, "selected_destination": destination_id, "ordering": ordering,
        "destinations": Destination.objects.order_by("country", "city"),
        "calculator_tours": calculator_tours,
        "my_bookings": Booking.objects.filter(customer=request.user).select_related(
            "tour", "tour__destination", "hotel"
        ) if request.user.is_authenticated else [],
    })


@login_required
@require_POST
# Клиент берётся из текущего сеанса.
def create_booking(request):
    form = BookingForm(request.POST)
    if form.is_valid():
        booking = form.save(commit=False)
        booking.customer = request.user
        booking.save()
        messages.success(request, f"Заявка на бронь №{booking.pk} отправлена.")
    else:
        messages.error(request, "Проверьте тур и количество туристов.")
    return redirect("home")


def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Аккаунт создан. Теперь можно бронировать туры.")
        return redirect("home")
    return render(request, "agency/register.html", {"form": form})


@login_required
@require_POST
# Отменить можно только свою новую заявку.
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, customer=request.user, status="new")
    booking.status = "cancelled"
    booking.save(update_fields=["status", "updated_at"])
    messages.success(request, "Заявка отменена.")
    return redirect("home")

  
# Показываем дружелюбную страницу для неизвестного адреса в production.
def page_not_found(request, exception):
    return render(request, "agency/404.html", status=404)
