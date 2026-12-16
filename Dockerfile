FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
# Сначала устанавливаем зависимости для сборки сайта.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Собираем CSS, JavaScript и изображения для сайта.
RUN python manage.py collectstatic --noinput
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000"]
