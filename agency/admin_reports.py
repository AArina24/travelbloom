from io import BytesIO
from django.contrib.auth import get_user_model
from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpResponse
from django.shortcuts import render
from openpyxl import Workbook
from .models import Booking, Destination, Tour

User = get_user_model()

def _admin_context(request):
    from .admin import site
    return site.each_context(request)
REPORT_MODELS = {"destinations": ("Направления", Destination), "tours": ("Туры", Tour), "bookings": ("Бронирования", Booking), "users": ("Пользователи", User)}
PRIVATE_USER_FIELDS = {"password", "last_login", "is_superuser", "is_staff", "is_active", "groups", "user_permissions"}


@staff_member_required
def export_report(request):
    selected_model = request.POST.get("model", request.GET.get("model", "bookings"))
    if selected_model not in REPORT_MODELS:
        selected_model = "bookings"
    label, model = REPORT_MODELS[selected_model]
    fields = [field for field in model._meta.concrete_fields if field.name not in PRIVATE_USER_FIELDS and field.attname not in PRIVATE_USER_FIELDS]
    if request.method == "POST" and request.POST.get("export") == "1":
        chosen = set(request.POST.getlist("fields"))
        selected_fields = [field for field in fields if field.name in chosen]
        if not selected_fields:
            return render(request, "admin/report_export.html", {"models": REPORT_MODELS, "selected_model": selected_model, "fields": fields, "error": "Выберите хотя бы одно поле.", **_admin_context(request)})
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = label[:31]
        sheet.append([str(field.verbose_name).capitalize() for field in selected_fields])
        for record in model.objects.all().iterator():
            row = []
            for field in selected_fields:
                value = getattr(record, field.name)
                if value is not None and not isinstance(value, (int, float, bool)):
                    value = str(value)
                    if value.startswith(("=", "+", "-", "@")):
                        value = "'" + value
                row.append(value)
            sheet.append(row)
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for column in sheet.columns:
            letter = column[0].column_letter
            sheet.column_dimensions[letter].width = min(max(max(len(str(cell.value or "")) for cell in column) + 2, 12), 42)
        output = BytesIO()
        workbook.save(output)
        response = HttpResponse(output.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        response["Content-Disposition"] = f'attachment; filename="travel_{selected_model}.xlsx"'
        return response
    return render(request, "admin/report_export.html", {"models": REPORT_MODELS, "selected_model": selected_model, "fields": fields, **_admin_context(request)})
