from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from apps.accounts.domain.enums import AccountType
from apps.accounts.infrastructure.django.models import Consent, User


class UserSerializer(serializers.ModelSerializer):
    phone_verified = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "phone",
            "email",
            "full_name",
            "account_type",
            "province",
            "preferred_language",
            "phone_verified",
            "date_joined",
        )
        read_only_fields = ("id", "phone", "account_type", "phone_verified", "date_joined")


class RegisterSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField(required=False, allow_blank=True)
    account_type = serializers.ChoiceField(choices=AccountType.choices())
    province = serializers.IntegerField(required=False, allow_null=True)
    password = serializers.CharField(write_only=True, min_length=8)

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value


class ConsentSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(read_only=True)

    class Meta:
        model = Consent
        fields = ("id", "scope", "granted_to", "created_at", "revoked_at", "is_active")
        read_only_fields = ("id", "created_at", "revoked_at", "is_active")


class OtpRequestResultSerializer(serializers.Serializer):
    detail = serializers.CharField()
    expires_in = serializers.IntegerField()


class OtpVerifySerializer(serializers.Serializer):
    code = serializers.RegexField(r"^\d{6}$", error_messages={"invalid": "O código tem 6 dígitos."})
