from django.db.models import Avg, Count, Q
from django.db.models.deletion import ProtectedError
from rest_framework import generics, status, viewsets
from rest_framework.permissions import SAFE_METHODS, AllowAny, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Booking, Destination, Hotel, Tour
from .serializers import BookingSerializer, DestinationSerializer, HotelSerializer, RegistrationSerializer, TourSerializer


class RegistrationAPIView(generics.CreateAPIView):
    serializer_class = RegistrationSerializer
    permission_classes = (AllowAny,)


class CatalogPermission(BasePermission):
    """Гости читают каталог, изменения доступны только сотрудникам."""

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or (request.user.is_authenticated and request.user.is_staff)


class CatalogViewSet(viewsets.ModelViewSet):
    permission_classes = (CatalogPermission,)

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response({"detail": "Запись используется в связанных данных."}, status=status.HTTP_409_CONFLICT)


class DestinationViewSet(CatalogViewSet):
    queryset = Destination.objects.all()
    serializer_class = DestinationSerializer


class HotelViewSet(CatalogViewSet):
    queryset = Hotel.objects.select_related("destination").all()
    serializer_class = HotelSerializer


class TourViewSet(CatalogViewSet):
    serializer_class = TourSerializer

    def get_queryset(self):
        queryset = Tour.objects.select_related("destination").all()
        query = self.request.query_params.get("q", "").strip()
        destination = self.request.query_params.get("destination", "").strip()
        ordering = self.request.query_params.get("ordering", "start_date")
        if query:
            queryset = queryset.filter(Q(title__icontains=query) | Q(description__icontains=query) | Q(destination__city__icontains=query) | Q(destination__country__icontains=query))
        if destination.isdigit():
            queryset = queryset.filter(destination_id=destination)
        if ordering in {"price", "-price", "start_date", "-start_date", "title", "-title"}:
            queryset = queryset.order_by(ordering)
        return queryset


# Обычный пользователь видит только свои заявки.
class BookingViewSet(viewsets.ModelViewSet):
    serializer_class = BookingSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        queryset = Booking.objects.select_related("tour", "tour__destination", "customer")
        return queryset.all() if self.request.user.is_staff else queryset.filter(customer=self.request.user)

    def perform_create(self, serializer):
        serializer.save(customer=self.request.user)


class StatisticsAPIView(APIView):
    permission_classes = (AllowAny,)

    def get(self, request):
        # Считаем цены и заявки отдельно, чтобы не дублировать строки.
        destinations = list(Destination.objects.order_by("city"))
        prices_by_id = dict(Tour.objects.values("destination_id").annotate(
            value=Avg("price")).values_list("destination_id", "value"))
        active = Booking.objects.exclude(status="cancelled")
        bookings_by_id = dict(active.values("tour__destination_id").annotate(
            value=Count("id")).values_list("tour__destination_id", "value"))
        labels = [item.city for item in destinations]
        prices = [round(float(prices_by_id.get(item.pk) or 0), 2) for item in destinations]
        popularity = [bookings_by_id.get(item.pk, 0) for item in destinations]
        ratings = [float(item.rating) for item in destinations]
        countries = list(Destination.objects.values("country").annotate(
            rating=Avg("rating")).order_by("country"))
        seasons = [Q(tour__start_date__month__in=[3, 4, 5]), Q(tour__start_date__month__in=[6, 7, 8]), Q(tour__start_date__month__in=[9, 10, 11]), Q(tour__start_date__month__in=[12, 1, 2])]
        counts = [active.filter(condition).count() for condition in seasons]
        total = sum(counts)
        season_percent = [round(value * 100 / total, 1) if total else 0 for value in counts]
        if total:
            largest = counts.index(max(counts))
            season_percent[largest] = round(season_percent[largest] + 100 - sum(season_percent), 1)
        return Response({
            "labels": labels, "prices": prices, "popularity": popularity, "ratings": ratings,
            "country_labels": [item["country"] for item in countries],
            "country_ratings": [round(float(item["rating"]), 1) for item in countries],
            "seasons": ["Весна", "Лето", "Осень", "Зима"], "season_counts": counts,
            "season_percent": season_percent,
        })
