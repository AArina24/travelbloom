from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin
from django.urls import path, reverse

from .admin_reports import export_report
from .models import Booking, Destination, Tour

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
        # Only show counts and links for models the administrator can view.
        for model, label in (
            (User, "Пользователи"), (Destination, "Направления"),
            (Tour, "Туры"), (Booking, "Бронирования"),
        ):
            if model not in visible:
                continue
            opts = model._meta
            cards.append({
                "label": label,
                "count": model.objects.count(),
                "url": reverse(f"admin:{opts.app_label}_{opts.model_name}_changelist"),
                "new_count": Booking.objects.filter(status="new").count() if model is Booking else None,
            })
        recent_bookings = []
        if Booking in visible:
            recent_bookings = [
                {"record": booking, "url": reverse("admin:agency_booking_change", args=[booking.pk])}
                for booking in Booking.objects.select_related("customer", "tour").order_by("-created_at")[:5]
            ]
        recent_users = []
        if User in visible:
            recent_users = [
                {"record": user, "url": reverse("admin:auth_user_change", args=[user.pk])}
                for user in User.objects.order_by("-date_joined")[:5]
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
    # Django's UserAdmin handles password changes and permission validation.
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


@admin.register(Booking, site=site)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "tour", "travelers", "status", "created_at", "updated_at")
    list_filter = ("status", "created_at")
    search_fields = ("customer__username", "tour__title", "tour__destination__city")
    readonly_fields = ("created_at", "updated_at")
