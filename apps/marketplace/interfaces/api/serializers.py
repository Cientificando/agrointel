from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.core.application.flags import is_enabled
from apps.core.domain import flags
from apps.marketplace.application.services import reputation
from apps.marketplace.infrastructure.django.models import Listing, Offer, Order, Review


class ReputationSerializer(serializers.Serializer):
    average = serializers.FloatField(allow_null=True)
    reviews = serializers.IntegerField()
    delivered_orders = serializers.IntegerField()


class ListingSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source="owner.full_name", read_only=True)
    owner_reputation = serializers.SerializerMethodField()

    @extend_schema_field(ReputationSerializer(allow_null=True))
    def get_owner_reputation(self, obj: Listing) -> dict | None:
        """PRD-07.7 (flag `orders_full`)."""
        return reputation(obj.owner_id) if is_enabled(flags.ORDERS_FULL) else None

    class Meta:
        model = Listing
        fields = (
            "id",
            "kind",
            "status",
            "title",
            "description",
            "crop",
            "quantity",
            "unit",
            "price_kz",
            "province",
            "available_from",
            "harvest",
            "photo",
            "owner",
            "owner_name",
            "owner_reputation",
            "created_at",
        )
        read_only_fields = ("id", "status", "owner", "owner_name", "owner_reputation", "created_at")


class OfferSerializer(serializers.ModelSerializer):
    class Meta:
        model = Offer
        fields = ("id", "listing", "author", "quantity", "price_kz", "message", "status", "created_at")
        read_only_fields = ("id", "author", "status", "created_at")


class OrderSerializer(serializers.ModelSerializer):
    total_kz = serializers.DecimalField(max_digits=16, decimal_places=2, read_only=True)

    class Meta:
        model = Order
        fields = (
            "id",
            "offer",
            "seller",
            "buyer",
            "quantity",
            "unit",
            "unit_price_kz",
            "total_kz",
            "status",
            "created_at",
        )
        read_only_fields = fields


class OrderReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ("id", "order", "author", "target", "rating", "comment", "created_at")
        read_only_fields = ("id", "order", "author", "target", "created_at")
        extra_kwargs = {"rating": {"min_value": 1, "max_value": 5}}
