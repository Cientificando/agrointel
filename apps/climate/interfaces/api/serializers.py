from rest_framework import serializers

from apps.climate.infrastructure.django.models import Alert


class AlertSerializer(serializers.ModelSerializer):
    rule = serializers.CharField(source="rule.code", read_only=True)

    class Meta:
        model = Alert
        fields = (
            "id",
            "rule",
            "severity",
            "message",
            "data",
            "province",
            "municipality",
            "farm",
            "pest_code",
            "created_at",
            "valid_until",
        )
        read_only_fields = fields


class ForecastQuerySerializer(serializers.Serializer):
    farm = serializers.UUIDField()


class HourlySerializer(serializers.Serializer):
    time = serializers.DateTimeField()
    temperature_c = serializers.FloatField()
    humidity_pct = serializers.FloatField()
    precipitation_mm = serializers.FloatField()


class DailySerializer(serializers.Serializer):
    date = serializers.DateField()
    max_c = serializers.FloatField()


class ForecastSerializer(serializers.Serializer):
    latitude = serializers.FloatField()
    longitude = serializers.FloatField()
    precipitation_24h_mm = serializers.FloatField()
    daily = DailySerializer(many=True)
    hourly = HourlySerializer(many=True)
