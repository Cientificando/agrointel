from rest_framework import serializers

from apps.prices.infrastructure.django.models import PricePoint


class PricePointSerializer(serializers.ModelSerializer):
    class Meta:
        model = PricePoint
        fields = (
            "id",
            "crop",
            "province",
            "market",
            "price_kz",
            "unit",
            "observed_on",
            "source",
            "source_note",
            "created_at",
        )
        read_only_fields = ("id", "created_at")


class SummaryQuerySerializer(serializers.Serializer):
    crop = serializers.IntegerField()
    province = serializers.IntegerField(required=False)
    unit = serializers.CharField(required=False, default="kg")
    days = serializers.IntegerField(required=False, default=30, min_value=1, max_value=365)


class SummarySerializer(serializers.Serializer):
    count = serializers.IntegerField()
    minimum = serializers.DecimalField(max_digits=14, decimal_places=2, allow_null=True)
    median = serializers.DecimalField(max_digits=14, decimal_places=2, allow_null=True)
    maximum = serializers.DecimalField(max_digits=14, decimal_places=2, allow_null=True)
