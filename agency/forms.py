from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from .models import Booking, Tour

User = get_user_model()


# Django проверяет пароль при регистрации.
class RegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Электронная почта")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")


# Проверяем тур и число туристов перед сохранением.
class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ("tour", "travelers")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["tour"].queryset = Tour.objects.select_related("destination").order_by("start_date")
        self.fields["tour"].label = "Выберите тур"
        self.fields["travelers"].label = "Туристы"
        self.fields["travelers"].min_value = 1
        self.fields["travelers"].max_value = 20
