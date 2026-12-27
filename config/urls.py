from django.contrib.auth import views as auth_views
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.permissions import AllowAny
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from agency.admin import site
from agency.views import BookingViewSet, DestinationViewSet, HotelViewSet, RegistrationAPIView, StatisticsAPIView, TourViewSet

# Роутер создаёт адреса для методов API.
router = DefaultRouter()
router.register("destinations", DestinationViewSet)
router.register("hotels", HotelViewSet)
router.register("tours", TourViewSet, basename="tour")
router.register("bookings", BookingViewSet, basename="booking")

# Общие адреса сайта, админки и документации API.
urlpatterns = [
    path("", include("agency.urls")),
    path("admin/", site.urls),
    path("api/register/", RegistrationAPIView.as_view(), name="api_register"),
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/stats/", StatisticsAPIView.as_view(), name="api_stats"),
    path("api/schema/", SpectacularAPIView.as_view(permission_classes=[AllowAny]), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema", permission_classes=[AllowAny]), name="swagger"),
    path("api/", include(router.urls)),
]

handler404 = "agency.pages.page_not_found"
