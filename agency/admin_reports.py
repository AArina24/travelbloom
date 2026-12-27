from datetime import date, datetime
from io import BytesIO

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import render
from openpyxl import Workbook

from .models import Booking, Destination, Hotel, Tour

User = get_user_model()
REPORT_MODELS = {
    "destinations": ("Направления", Destination),
    "tours": ("Туры", Tour),
    "hotels": ("Отели", Hotel),
    "bookings": ("Бронирования", Booking),
    "users": ("Пользователи", User),
}
PRIVATE_USER_FIELDS = {
    "password", "last_login", "is_superuser", "is_staff", "is_active",
    "groups", "user_permissions",
}


def _admin_context(request):
    from .admin import site
    return site.each_context(request)


def _public_fields(model):
    # Не включаем пароли и права доступа в отчёт.
    return [
        field for field in model._meta.concrete_fields
        if field.name not in PRIVATE_USER_FIELDS and field.attname not in PRIVATE_USER_FIELDS
    ]


def _excel_value(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat(sep=" ") if isinstance(value, datetime) else value.isoformat()
    if value is None or isinstance(value, (int, float, bool)):
        return value
    value = str(value)
    # Защищаем текстовые ячейки от выполнения формул Excel.
    if value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


@staff_member_required
def export_report(request):
    from .admin import site

    # Сотрудник выгружает только доступные ему таблицы.
    allowed = {
        key: (label, model) for key, (label, model) in REPORT_MODELS.items()
        if site._registry[model].has_view_or_change_permission(request)
    }
    if not allowed:
        raise PermissionDenied
    if request.method == "POST":
        selected_tables = set(request.POST.getlist("tables"))
        if selected_tables - set(allowed):
            raise PermissionDenied
    else:
        selected_tables = {"bookings"} if "bookings" in allowed else {next(iter(allowed))}
    tables = []
    selections = {}
    for key, (label, model) in allowed.items():
        fields = _public_fields(model)
        chosen = set(request.POST.getlist(f"fields_{key}")) if request.method == "POST" else {f.name for f in fields}
        selections[key] = [field for field in fields if field.name in chosen]
        tables.append({
            "key": key, "label": label, "selected": key in selected_tables,
            "fields": [{"name": field.name, "label": str(field.verbose_name).capitalize(),
                        "checked": field.name in chosen} for field in fields],
        })

    error = ""
    if request.method == "POST":
        if not selected_tables:
            error = "Выберите хотя бы одну таблицу."
        elif any(not selections[key] for key in selected_tables):
            error = "Для каждой выбранной таблицы отметьте хотя бы одно поле."
        else:
            # Каждая выбранная таблица попадёт на отдельный лист.
            workbook = Workbook()
            workbook.remove(workbook.active)
            for key, (label, model) in allowed.items():
                if key not in selected_tables:
                    continue
                fields = selections[key]
                sheet = workbook.create_sheet(label)
                sheet.append([str(field.verbose_name).capitalize() for field in fields])
                queryset = model.objects.all()
                relations = [field.name for field in fields if field.many_to_one]
                if relations:
                    queryset = queryset.select_related(*relations)
                for record in queryset.iterator():
                    sheet.append([_excel_value(getattr(record, field.name)) for field in fields])
                sheet.freeze_panes = "A2"
                sheet.auto_filter.ref = sheet.dimensions
                for column in sheet.columns:
                    letter = column[0].column_letter
                    width = max(len(str(cell.value or "")) for cell in column) + 2
                    sheet.column_dimensions[letter].width = min(max(width, 12), 42)
            output = BytesIO()
            workbook.save(output)
            response = HttpResponse(
                output.getvalue(),
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            response["Content-Disposition"] = 'attachment; filename="travelbloom_report.xlsx"'
            return response

    return render(request, "admin/report_export.html", {"tables": tables, "error": error, **_admin_context(request)})
