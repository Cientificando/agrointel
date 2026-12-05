from decimal import Decimal
from typing import Any

from rest_framework import serializers

from apps.farms.infrastructure.django.models import Plot
from apps.seasons.infrastructure.django.models import Activity, Harvest, Season


class _OwnedQuerysetMixin:
    """Restringe um campo relacional aos objetos do utilizador autenticado."""

    owned_field: str = ""
    owned_model: Any = None
    owner_lookup: str = ""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request is not None and request.user.is_authenticated:
            self.fields[self.owned_field].queryset = self.owned_model.objects.filter(
                **{self.owner_lookup: request.user}
            )


class SeasonSerializer(_OwnedQuerysetMixin, serializers.ModelSerializer):
    owned_field, owned_model, owner_lookup = "plot", Plot, "farm__owner"
    plot = serializers.PrimaryKeyRelatedField(queryset=Plot.objects.none())

    class Meta:
        model = Season
        fields = (
            "id",
            "plot",
            "crop",
            "variety",
            "status",
            "planting_date",
            "expected_harvest_date",
            "closed_at",
            "notes",
            "source",
            "created_at",
        )
        read_only_fields = ("id", "status", "closed_at", "created_at")
        validators: list = []  # regras no domínio, não no serializer


class ActivitySerializer(_OwnedQuerysetMixin, serializers.ModelSerializer):
    owned_field, owned_model, owner_lookup = "season", Season, "plot__farm__owner"
    season = serializers.PrimaryKeyRelatedField(queryset=Season.objects.none())

    class Meta:
        model = Activity
        fields = ("id", "season", "kind", "date", "description", "cost_kz", "labor_days", "created_at")
        read_only_fields = ("id", "created_at")
        extra_kwargs = {"cost_kz": {"min_value": 0}, "labor_days": {"min_value": 0}}


class HarvestSerializer(serializers.ModelSerializer):
    class Meta:
        model = Harvest
        fields = ("id", "season", "date", "quantity_kg", "quality", "lost_kg", "created_at")
        read_only_fields = ("id", "season", "created_at")


class RecordHarvestSerializer(serializers.Serializer):
    date = serializers.DateField()
    quantity_kg = serializers.DecimalField(max_digits=12, decimal_places=2)
    quality = serializers.ChoiceField(choices=[("A", "A"), ("B", "B"), ("C", "C")], default="A")
    lost_kg = serializers.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    close = serializers.BooleanField(default=False)


class MarkLostSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, max_length=500)
