from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import BookingForm, RegistrationForm
from .models import Booking, Destination, Tour

# Original illustrations are used for known cities, with a fallback for new ones.
CITY_ART = {
    "Париж": "paris", "Рим": "rome", "Токио": "tokyo",
    "Дубай": "dubai", "Бангкок": "bangkok",
}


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
    cards = [
        {"tour": tour, "image": f"agency/images/{CITY_ART.get(tour.destination.city, 'landscape')}.svg"}
        for tour in tours
    ]
    # The calculator uses the complete catalog even when search is filtered.
    calculator_tours = Tour.objects.select_related("destination").order_by("start_date", "title")
    return render(request, "agency/index.html", {
        "cards": cards, "query": query, "selected_destination": destination_id, "ordering": ordering,
        "destinations": Destination.objects.order_by("country", "city"),
        "calculator_tours": calculator_tours,
        "my_bookings": Booking.objects.filter(customer=request.user).select_related(
            "tour", "tour__destination"
        ) if request.user.is_authenticated else [],
    })


@login_required
@require_POST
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
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, customer=request.user, status="new")
    booking.status = "cancelled"
    booking.save(update_fields=["status", "updated_at"])
    messages.success(request, "Заявка отменена.")
    return redirect("home")
