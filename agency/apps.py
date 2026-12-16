from django.apps import AppConfig


# Настройки приложения для Django.
class AgencyConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "agency"
    verbose_name = "Туристическое агентство"
