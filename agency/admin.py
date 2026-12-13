from django.contrib import admin
from django.urls import path, reverse
from .admin_reports import export_report
from .models import Booking, Destination, Tour


class TravelAdminSite(admin.AdminSite):
    site_header = "TravelBloom — управление"
    site_title = "TravelBloom"
    index_title = "Административная панель"

    def get_urls(self):
        return [path("reports/", self.admin_view(export_report), name="report_export")] + super().get_urls()

    def index(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context["report_url"] = reverse("admin:report_export")
        return super().index(request, extra_context=extra_context)


site = TravelAdminSite(name="admin")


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
