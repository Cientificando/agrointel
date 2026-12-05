from rest_framework import serializers

from apps.messaging.infrastructure.django.models import Notification, NotificationPreference


class NotificationSerializer(serializers.ModelSerializer):
    is_read = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = ("id", "channel", "template", "body", "context", "status", "created_at", "read_at", "is_read")
        read_only_fields = fields

    def get_is_read(self, obj: Notification) -> bool:
        return obj.read_at is not None


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPreference
        fields = ("whatsapp_enabled", "sms_enabled")


class MarkAllReadSerializer(serializers.Serializer):
    updated = serializers.IntegerField()
