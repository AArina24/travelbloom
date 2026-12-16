from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from .models import Booking, Destination, Tour

User = get_user_model()


class RegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    email = serializers.EmailField(required=True)

    class Meta:
        model = User
        fields = ("id", "username", "email", "password")

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)

    def validate(self, attrs):
        # Для API действуют те же правила пароля, что и для сайта.
        try:
            validate_password(attrs["password"], User(username=attrs["username"], email=attrs["email"]))
        except DjangoValidationError as error:
            raise serializers.ValidationError({"password": error.messages}) from error
        return attrs


# Сериализаторы преобразуют записи базы в JSON и обратно.
class DestinationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Destination
        fields = ("id", "country", "city", "rating", "created_at", "updated_at")
        read_only_fields = ("created_at", "updated_at")


class TourSerializer(serializers.ModelSerializer):
    destination_name = serializers.StringRelatedField(source="destination", read_only=True)

    class Meta:
        model = Tour
        fields = ("id", "destination", "destination_name", "title", "description", "start_date", "end_date", "price", "created_at", "updated_at")
        read_only_fields = ("created_at", "updated_at")
        extra_kwargs = {"price": {"min_value": Decimal("0.01")}}

    def validate(self, attrs):
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start and end and end < start:
            raise serializers.ValidationError({"end_date": "Дата окончания должна быть не раньше даты начала."})
        return attrs


class BookingSerializer(serializers.ModelSerializer):
    customer = serializers.StringRelatedField(read_only=True)
    total_price = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = Booking
        fields = ("id", "tour", "customer", "travelers", "status", "total_price", "created_at", "updated_at")
        read_only_fields = ("status", "created_at", "updated_at")
        extra_kwargs = {"travelers": {"min_value": 1, "max_value": 20}}
