import os
from django.core.asgi import get_asgi_application
# Указываем Django файл общих настроек.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
application = get_asgi_application()
