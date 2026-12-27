from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from datetime import timedelta

from .models import Booking, Hotel, Tour

User = get_user_model()


class RegistrationForm(UserCreationForm):
    # Пароль проверяется штатными валидаторами Django.
    email = forms.EmailField(required=True, label="Электронная почта")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")


class BookingForm(forms.ModelForm):
    # Оформление заявки с датой, отелем, транспортом и числом гостей.
    check_in_date = forms.DateField(
        label="Дата начала поездки",
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    nights = forms.IntegerField(label="Ночей в отеле", min_value=0, max_value=30, initial=0)
    travelers = forms.IntegerField(label="Туристов", min_value=1, max_value=20, initial=1)\n    hotel = forms.ModelChoiceField(
        queryset=Hotel.objects.none(), required=False, empty_label="Без отеля",
        label="Отель",
    )

    class Meta:
        model = Booking
        fields = ("tour", "check_in_date", "nights", "hotel", "transport", "travelers")
        widgets = {
            "tour": forms.HiddenInput(),
            "transport": forms.Select(),
            "travelers": forms.NumberInput(attrs={"min": 1, "max": 20}),
        }
        labels = {"transport": "Транспорт", "travelers": "Туристов"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["tour"].queryset = Tour.objects.select_related("destination").order_by("start_date")
        self.fields["hotel"].queryset = Hotel.objects.select_related("destination").order_by("nightly_rate", "name")
        self.fields["travelers"].min_value = 1
        self.fields["travelers"].max_value = 20

    def clean(self):
        cleaned = super().clean()
        tour = cleaned.get("tour")
        check_in_date = cleaned.get("check_in_date")
        nights = cleaned.get("nights")
        hotel = cleaned.get("hotel")

        if tour and check_in_date and not tour.start_date <= check_in_date <= tour.end_date:
            self.add_error("check_in_date", "Выберите дату в периоде выбранного тура.")
        if tour and check_in_date and nights is not None and nights > 0:
            if check_in_date + timedelta(days=nights) > tour.end_date:
                self.add_error("nights", "Столько ночей не помещается в даты выбранного тура.")
        if tour and hotel and hotel.destination_id != tour.destination_id:
            self.add_error("hotel", "Выберите отель в городе выбранного тура.")
        if hotel and nights == 0:
            self.add_error("nights", "Для проживания в отеле укажите хотя бы одну ночь.")
        if not hotel and nights and nights > 0:
            self.add_error("hotel", "Выберите отель или оставьте количество ночей равным 0.")
        return cleaned
