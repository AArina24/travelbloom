from django.db.models import Avg, Count, Q
from django.db.models.deletion import ProtectedError
from rest_framework import generics, status, viewsets
from rest_framework.permissions import SAFE_METHODS, AllowAny, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Booking, Destination, Tour
from .serializers import BookingSerializer, DestinationSerializer, RegistrationSerializer, TourSerializer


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
        destinations = list(Destination.objects.annotate(average_price=Avg("tours__price"), tour_count=Count("tours", distinct=True), booking_count=Count("tours__bookings", distinct=True)).order_by("city"))
        labels = [item.city for item in destinations]
        prices = [round(float(item.average_price or 0), 2) for item in destinations]
        popularity = [item.booking_count or item.tour_count for item in destinations]
        ratings = [float(item.rating) for item in destinations]
        seasons = [Q(tour__start_date__month__in=[3, 4, 5]), Q(tour__start_date__month__in=[6, 7, 8]), Q(tour__start_date__month__in=[9, 10, 11]), Q(tour__start_date__month__in=[12, 1, 2])]
        counts = [Booking.objects.filter(condition).count() for condition in seasons]
        total = sum(counts)
        season_percent = [round(value * 100 / total) if total else 0 for value in counts]
        if total and sum(season_percent) < 100:
            season_percent[counts.index(max(counts))] += 100 - sum(season_percent)
        return Response({"labels": labels, "prices": prices, "popularity": popularity, "ratings": ratings, "seasons": ["Весна", "Лето", "Осень", "Зима"], "season_percent": season_percent})
