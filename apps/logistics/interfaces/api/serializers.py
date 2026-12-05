from rest_framework import serializers

from apps.logistics.infrastructure.django.models import Carrier, FreightProposal, FreightRequest
from apps.marketplace.models import Order


class CarrierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Carrier
        fields = ("vehicle", "capacity_kg", "provinces")


class FreightRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = FreightRequest
        fields = (
            "id",
            "origin_province",
            "origin_municipality",
            "destination_province",
            "destination_municipality",
            "cargo_description",
            "cargo_kg",
            "window_start",
            "window_end",
            "status",
            "order",
            "created_at",
        )
        read_only_fields = ("id", "status", "created_at")
        validators: list = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        user = getattr(request, "user", None)
        self.fields["order"].queryset = (
            Order.objects.filter(seller=user) | Order.objects.filter(buyer=user)
            if user is not None and user.is_authenticated
            else Order.objects.none()
        )


class FreightProposalSerializer(serializers.ModelSerializer):
    class Meta:
        model = FreightProposal
        fields = ("id", "request", "carrier", "price_kz", "message", "status", "created_at")
        read_only_fields = ("id", "carrier", "status", "created_at")


class RouteSerializer(serializers.Serializer):
    origin = serializers.CharField()
    destination = serializers.CharField()
    window_start = serializers.DateField()
    window_end = serializers.DateField()
    total_cargo_kg = serializers.DecimalField(max_digits=14, decimal_places=2)
    requests = serializers.ListField(child=serializers.UUIDField())
