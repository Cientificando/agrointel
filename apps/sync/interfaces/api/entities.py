"""Entidades sincronizáveis: validação de formato (serializers) e delegação nos serviços.

Cada `upsert` chama os mesmos casos de uso da API normal, por isso RD-01 a RD-07 e as
validações de domínio aplicam-se também no push (CLAUDE.md §7, F1.4).
"""

from typing import Any

from rest_framework import serializers

from apps.core.domain.errors import DomainError
from apps.diagnosis.infrastructure.django.models import Diagnosis
from apps.farms.application import services as farm_services
from apps.farms.infrastructure.django.models import Farm, Plot
from apps.marketplace.application import services as market_services
from apps.marketplace.infrastructure.django.models import Listing
from apps.seasons.application import services as season_services
from apps.seasons.infrastructure.django.models import Activity, Harvest, Season
from apps.sync.application.services import EntityHandler

READ_ONLY = ("id", "created_at", "updated_at", "deleted_at")


class _Owned(serializers.ModelSerializer):
    """Restringe as chaves estrangeiras aos registos do próprio utilizador (PRD-15.3)."""

    owned: dict[str, tuple[Any, str]] = {}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        for field, (model, lookup) in self.owned.items():
            self.fields[field].queryset = model.objects.filter(**{lookup: user}) if user else model.objects.none()


class FarmSync(_Owned):
    class Meta:
        model = Farm
        fields = ("id", "name", "province", "municipality", "latitude", "longitude", "source", *READ_ONLY[1:])
        read_only_fields = READ_ONLY


class PlotSync(_Owned):
    owned = {"farm": (Farm, "owner")}
    farm = serializers.PrimaryKeyRelatedField(queryset=Farm.objects.none())
    geometry = serializers.JSONField(required=False, allow_null=True)

    class Meta:
        model = Plot
        fields = ("id", "farm", "name", "area_ha", "irrigation", "soil_type", "geometry", *READ_ONLY[1:])
        read_only_fields = READ_ONLY


class SeasonSync(_Owned):
    owned = {"plot": (Plot, "farm__owner")}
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
            *READ_ONLY[1:],
        )
        read_only_fields = (*READ_ONLY, "status", "closed_at")
        validators: list = []


class ActivitySync(_Owned):
    owned = {"season": (Season, "plot__farm__owner")}
    season = serializers.PrimaryKeyRelatedField(queryset=Season.objects.none())

    class Meta:
        model = Activity
        fields = ("id", "season", "kind", "date", "description", "cost_kz", "labor_days", *READ_ONLY[1:])
        read_only_fields = READ_ONLY


class HarvestSync(_Owned):
    owned = {"season": (Season, "plot__farm__owner")}
    season = serializers.PrimaryKeyRelatedField(queryset=Season.objects.none())
    close = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        model = Harvest
        fields = ("id", "season", "date", "quantity_kg", "quality", "lost_kg", "close", *READ_ONLY[1:])
        read_only_fields = READ_ONLY


class ListingSync(_Owned):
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
            *READ_ONLY[1:],
        )
        read_only_fields = (*READ_ONLY, "status")


class DiagnosisSync(serializers.ModelSerializer):
    """Só metadados: a fotografia sobe por `POST /api/v1/diagnosis/`."""

    pest: serializers.SlugRelatedField = serializers.SlugRelatedField(
        source="final_pest", slug_field="code", read_only=True
    )
    predicted_pest: serializers.SlugRelatedField = serializers.SlugRelatedField(slug_field="code", read_only=True)

    class Meta:
        model = Diagnosis
        fields = (
            "id",
            "season",
            "crop",
            "status",
            "confidence",
            "model_version",
            "predicted_pest",
            "pest",
            "reviewer_notes",
            *READ_ONLY[1:],
        )
        read_only_fields = fields


def _validated(serializer_cls, user, obj, data) -> dict:
    serializer = serializer_cls(instance=obj, data=data, partial=obj is not None, user=user)
    if not serializer.is_valid():
        detail = "; ".join(f"{field}: {' '.join(str(m) for m in msgs)}" for field, msgs in serializer.errors.items())
        raise DomainError(f"Dados inválidos — {detail}", "invalid")
    return dict(serializer.validated_data)


def upsert_farm(user, obj, record_id, data):
    vd = _validated(FarmSync, user, obj, data)
    if obj is None:
        return farm_services.create_farm(owner=user, id=record_id, **vd)
    return farm_services.update_farm(obj, **vd)


def upsert_plot(user, obj, record_id, data):
    vd = _validated(PlotSync, user, obj, data)
    farm = vd.pop("farm", obj.farm if obj else None)
    return farm_services.save_plot(farm=farm, user=user, plot=obj or Plot(pk=record_id), **vd)


def upsert_season(user, obj, record_id, data):
    vd = _validated(SeasonSync, user, obj, data)
    if obj is None:
        plot = vd.pop("plot")
        return season_services.create_season(user=user, plot=plot, id=record_id, **vd)
    vd.pop("plot", None)  # mudar de parcela não é permitido
    return season_services.update_season(obj, **vd)


def upsert_activity(user, obj, record_id, data):
    vd = _validated(ActivitySync, user, obj, data)
    if obj is None:
        return season_services.add_activity(season=vd.pop("season"), id=record_id, **vd)
    vd.pop("season", None)
    return season_services.update_activity(obj, **vd)


def upsert_harvest(user, obj, record_id, data):
    vd = _validated(HarvestSync, user, obj, data)
    close = vd.pop("close", False)
    if obj is None:
        return season_services.record_harvest(vd.pop("season"), close=close, id=record_id, **vd)
    vd.pop("season", None)
    return season_services.update_harvest(obj, **vd)


def upsert_listing(user, obj, record_id, data):
    vd = _validated(ListingSync, user, obj, data)
    if obj is None:
        return market_services.publish_listing(owner=user, id=record_id, **vd)
    return market_services.update_listing(obj, **vd)


def _dump(serializer_cls):
    return lambda obj: dict(serializer_cls(obj).data)


HANDLERS: dict[str, EntityHandler] = {
    h.name: h
    for h in (
        EntityHandler("farm", Farm, "owner", _dump(FarmSync), upsert_farm),
        EntityHandler("plot", Plot, "farm__owner", _dump(PlotSync), upsert_plot),
        EntityHandler("season", Season, "plot__farm__owner", _dump(SeasonSync), upsert_season),
        EntityHandler("activity", Activity, "season__plot__farm__owner", _dump(ActivitySync), upsert_activity),
        EntityHandler("harvest", Harvest, "season__plot__farm__owner", _dump(HarvestSync), upsert_harvest),
        EntityHandler("listing", Listing, "owner", _dump(ListingSync), upsert_listing),
        EntityHandler("diagnosis", Diagnosis, "owner", _dump(DiagnosisSync)),
    )
}
