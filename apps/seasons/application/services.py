"""Casos de uso do caderno de campo."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.core.domain.errors import DomainError
from apps.seasons.domain import rules
from apps.seasons.domain.enums import SeasonStatus
from apps.seasons.infrastructure.django.models import Activity, Harvest, Season


def _ensure_owner(plot, user) -> None:
    if plot.farm.owner_id != user.id:
        raise DomainError("A parcela não pertence ao utilizador.", "not_owner")


@transaction.atomic
def create_season(*, user, plot, **data) -> Season:
    """RD-02, RD-03."""
    _ensure_owner(plot, user)
    rules.validate_dates(data.get("planting_date"), data.get("expected_harvest_date"))
    return Season.objects.create(plot=plot, created_by=user, **data)


@transaction.atomic
def update_season(season: Season, **data) -> Season:
    for key, value in data.items():
        setattr(season, key, value)
    rules.validate_dates(season.planting_date, season.expected_harvest_date)
    season.save()
    return season


@transaction.atomic
def add_activity(*, season: Season, **data) -> Activity:
    rules.ensure_open(season.status)
    rules.ensure_non_negative(data.get("cost_kz", Decimal("0")), "custo")
    rules.ensure_non_negative(data.get("labor_days", Decimal("0")), "dias de trabalho")
    activity = Activity.objects.create(season=season, **data)
    if season.status == SeasonStatus.PLANNED:
        season.status = SeasonStatus.ACTIVE.value
        season.save(update_fields=["status", "updated_at"])
    return activity


@transaction.atomic
def record_harvest(season: Season, *, close: bool = False, **data) -> Harvest:
    """PRD-03.6 / RD-04."""
    season = Season.objects.select_for_update().get(pk=season.pk)
    rules.ensure_can_harvest(season.status)
    rules.ensure_non_negative(data.get("quantity_kg"), "quantidade")
    rules.ensure_non_negative(data.get("lost_kg", Decimal("0")), "perdas")
    harvest = Harvest.objects.create(season=season, **data)
    if close:
        season.status = SeasonStatus.HARVESTED.value
        season.closed_at = harvest.date
    elif season.status == SeasonStatus.PLANNED:
        season.status = SeasonStatus.ACTIVE.value
    season.save(update_fields=["status", "closed_at", "updated_at"])
    return harvest


@transaction.atomic
def update_activity(activity: Activity, **data) -> Activity:
    rules.ensure_non_negative(data.get("cost_kz"), "custo")
    rules.ensure_non_negative(data.get("labor_days"), "dias de trabalho")
    for key, value in data.items():
        setattr(activity, key, value)
    activity.save()
    return activity


@transaction.atomic
def update_harvest(harvest: Harvest, **data) -> Harvest:
    rules.ensure_can_harvest(harvest.season.status)
    rules.ensure_non_negative(data.get("quantity_kg"), "quantidade")
    rules.ensure_non_negative(data.get("lost_kg"), "perdas")
    for key, value in data.items():
        setattr(harvest, key, value)
    harvest.save()
    return harvest


@transaction.atomic
def mark_lost(season: Season, *, reason: str = "") -> Season:
    rules.ensure_open(season.status)
    season.status = SeasonStatus.LOST.value
    season.closed_at = timezone.localdate()
    if reason:
        season.notes = f"{season.notes}\nPerdida: {reason}".strip()
    season.save(update_fields=["status", "closed_at", "notes", "updated_at"])
    return season


def season_metrics(season: Season) -> rules.SeasonMetrics:
    cost = season.activities.aggregate(t=Sum("cost_kz"))["t"] or Decimal("0")
    totals = season.harvests.aggregate(kg=Sum("quantity_kg"), lost=Sum("lost_kg"))
    return rules.compute_metrics(
        area_ha=season.plot.area_ha,
        total_cost_kz=cost,
        harvested_kg=totals["kg"] or Decimal("0"),
        lost_kg=totals["lost"] or Decimal("0"),
    )


@dataclass(frozen=True)
class ActiveFarm:
    """Exploração com pelo menos uma campanha em curso (consulta para outros contextos)."""

    farm_id: str
    owner_id: str
    latitude: float | None
    longitude: float | None
    province_id: int
    municipality_id: int | None
    crop_ids: frozenset[int]


def active_farms(*, municipality_id: int | None = None, owner_id: Any = None) -> list[ActiveFarm]:
    qs = Season.objects.filter(status=SeasonStatus.ACTIVE.value).select_related("plot__farm")
    if municipality_id is not None:
        qs = qs.filter(plot__farm__municipality_id=municipality_id)
    if owner_id is not None:
        qs = qs.filter(plot__farm__owner_id=owner_id)
    farms: dict[str, ActiveFarm] = {}
    for season in qs:
        farm = season.plot.farm
        key = str(farm.pk)
        crops = farms[key].crop_ids if key in farms else frozenset()
        farms[key] = ActiveFarm(
            farm_id=key,
            owner_id=str(farm.owner_id),
            latitude=float(farm.latitude) if farm.latitude is not None else None,
            longitude=float(farm.longitude) if farm.longitude is not None else None,
            province_id=farm.province_id,
            municipality_id=farm.municipality_id,
            crop_ids=crops | {season.crop_id},
        )
    return list(farms.values())
