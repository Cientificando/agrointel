from rest_framework import serializers

from apps.marketplace.infrastructure.django.models import Listing, Offer, Order


class ListingSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source="owner.full_name", read_only=True)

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
            "created_at",
        )
        read_only_fields = ("id", "status", "owner", "owner_name", "created_at")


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
