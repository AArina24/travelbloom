from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin
from django.urls import path, reverse

from .admin_reports import export_report
from .models import Booking, Destination, Hotel, Tour

User = get_user_model()


class TravelAdminSite(admin.AdminSite):
    site_header = "TravelBloom — управление"
    site_title = "TravelBloom"
    index_title = "Административная панель"
    index_template = "agency/admin_dashboard.html"

    def get_urls(self):
        return [path("reports/", self.admin_view(export_report), name="report_export")] + super().get_urls()

    def get_app_list(self, request, app_label=None):
        apps = super().get_app_list(request, app_label)
        for app in apps:
            if app["app_label"] == "auth":
                app["name"] = "Учетные записи"
        return apps

    def index(self, request, extra_context=None):
        context = dict(extra_context or {})
        visible = {
            model for model, model_admin in self._registry.items()
            if model_admin.has_view_or_change_permission(request)
        }
        cards = []
        # Показываем разделы с учётом прав администратора.
        for model, label in (
            (User, "Пользователи"), (Destination, "Направления"),
            (Tour, "Туры"), (Hotel, "Отели"), (Booking, "Бронирования"),
        ):
            model_admin = self._registry[model]
            can_view = model in visible
            can_add = model_admin.has_add_permission(request)
            if not (can_view or can_add):
                continue
            opts = model._meta
            name = f"admin:{opts.app_label}_{opts.model_name}"
            cards.append({
                "label": label,
                "count": model.objects.count() if can_view else None,
                "url": reverse(name + "_changelist") if can_view else None,
                "add_url": reverse(name + "_add") if can_add else None,
            })
        recent_bookings = []
        if Booking in visible:
            recent_bookings = [
                {"record": booking, "url": reverse("admin:agency_booking_change", args=[booking.pk])}
                for booking in Booking.objects.select_related("customer", "tour", "hotel").order_by("-created_at")[:3]
            ]
        recent_users = []
        if User in visible:
            recent_users = [
                {"record": user, "url": reverse("admin:auth_user_change", args=[user.pk])}
                for user in User.objects.order_by("-date_joined")[:3]
            ]
        context.update({
            "dashboard_cards": cards, "recent_bookings": recent_bookings,
            "recent_users": recent_users, "show_users": User in visible,
            "show_bookings": Booking in visible,
            "report_url": reverse("admin:report_export") if visible else None,
        })
        return super().index(request, extra_context=context)


site = TravelAdminSite(name="admin")


@admin.register(User, site=site)
class TravelUserAdmin(UserAdmin):
    # Стандартная админка Django безопасно меняет пароли и права.
    list_display = ("username", "email", "first_name", "last_name", "is_staff", "is_active", "date_joined")
    list_filter = ("is_staff", "is_active", "date_joined")
    search_fields = ("username", "email", "first_name", "last_name")
    ordering = ("-date_joined",)


@admin.register(Destination, site=site)
class DestinationAdmin(admin.ModelAdmin):
    list_display = ("city", "country", "rating", "created_at", "updated_at")
    search_fields = ("city", "country")
    list_filter = ("country",)


@admin.register(Tour, site=site)
class TourAdmin(admin.ModelAdmin):
    list_display = ("title", "destination", "start_date", "end_date", "price", "updated_at")
    list_filter = ("destination__country", "start_date")
    search_fields = ("title", "destination__city", "destination__country")


@admin.register(Hotel, site=site)
class HotelAdmin(admin.ModelAdmin):
    list_display = ("name", "destination", "nightly_rate", "rating", "updated_at")
    list_filter = ("destination__country",)
    search_fields = ("name", "destination__city", "destination__country")


@admin.register(Booking, site=site)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "tour", "check_in_date", "hotel", "nights", "transport", "travelers", "status", "updated_at")
    list_filter = ("status", "created_at")
    search_fields = ("customer__username", "tour__title", "tour__destination__city", "hotel__name")
    readonly_fields = ("created_at", "updated_at")
