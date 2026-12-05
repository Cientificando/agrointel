from rest_framework import serializers

from apps.payments.interfaces.api.serializers import PaymentIntentSerializer
from apps.subscriptions.infrastructure.django.models import Plan, Subscription


class PlanSerializer(serializers.ModelSerializer):
    features: serializers.SlugRelatedField = serializers.SlugRelatedField(
        source="entitlements", slug_field="feature", many=True, read_only=True
    )

    class Meta:
        model = Plan
        fields = ("id", "code", "name", "price_kz", "period_days", "notes", "features")
        read_only_fields = fields


class SubscriptionSerializer(serializers.ModelSerializer):
    plan = PlanSerializer(read_only=True)
    payment = PaymentIntentSerializer(read_only=True)

    class Meta:
        model = Subscription
        fields = ("id", "plan", "status", "starts_at", "ends_at", "payment", "created_at")
        read_only_fields = fields


class SubscribeSerializer(serializers.Serializer):
    plan = serializers.SlugRelatedField(slug_field="code", queryset=Plan.objects.filter(is_active=True))
    idempotency_key = serializers.CharField(max_length=80)
