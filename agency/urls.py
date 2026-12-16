from django.urls import path
from django.contrib.auth import views as auth_views
from .pages import cancel_booking, create_booking, home, register

# Адреса страниц пользовательской части сайта.
urlpatterns = [
    path("", home, name="home"),
    path("register/", register, name="register"),
    path("login/", auth_views.LoginView.as_view(template_name="agency/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("bookings/create/", create_booking, name="create_booking"),
    path("bookings/<int:booking_id>/cancel/", cancel_booking, name="cancel_booking"),
]
