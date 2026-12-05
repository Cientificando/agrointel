from rest_framework import serializers

from apps.marketplace.infrastructure.django.models import Order
from apps.payments.infrastructure.django.models import PaymentIntent


class PaymentIntentSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentIntent
        fields = (
            "id",
            "order",
            "amount_kz",
            "status",
            "provider",
            "provider_reference",
            "instructions",
            "failure_reason",
            "created_at",
            "paid_at",
        )
        read_only_fields = fields


class PayOrderSerializer(serializers.Serializer):
    order = serializers.PrimaryKeyRelatedField(queryset=Order.objects.none())
    idempotency_key = serializers.CharField(max_length=80)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request is not None and request.user.is_authenticated:
            self.fields["order"].queryset = Order.objects.filter(buyer=request.user)
