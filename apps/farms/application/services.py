"""Casos de uso das explorações (PRD-03.1–03.3)."""

from django.db import transaction

from apps.core.domain.errors import DomainError
from apps.farms.domain import rules
from apps.farms.infrastructure.django.models import Crop, Farm, Plot


def _check_farm(*, province, municipality, latitude, longitude) -> None:
    rules.validate_municipality_in_province(municipality.province_id if municipality else None, province.id)
    rules.validate_coordinates(latitude, longitude)


@transaction.atomic
def create_farm(*, owner, **data) -> Farm:
    _check_farm(
        province=data["province"],
        municipality=data.get("municipality"),
        latitude=data.get("latitude"),
        longitude=data.get("longitude"),
    )
    return Farm.objects.create(owner=owner, created_by=owner, **data)


@transaction.atomic
def update_farm(farm: Farm, **data) -> Farm:
    for key, value in data.items():
        setattr(farm, key, value)
    _check_farm(
        province=farm.province,
        municipality=farm.municipality,
        latitude=farm.latitude,
        longitude=farm.longitude,
    )
    farm.save()
    return farm


@transaction.atomic
def save_plot(*, farm: Farm, user, plot: Plot | None = None, **data) -> Plot:
    """Cria ou atualiza uma parcela, garantindo RD-01 e PRD-03.2."""
    if farm.owner_id != user.id:
        raise DomainError("Não pode alterar parcelas de uma exploração que não é sua.", "not_owner")
    plot = plot or Plot(farm=farm)
    plot.farm = farm
    for key, value in data.items():
        setattr(plot, key, value)
    rules.validate_area(plot.area_ha)
    rules.validate_geojson_polygon(plot.geometry)
    plot.save()
    return plot


def crop_names(crop_ids) -> list[str]:
    """Nomes das culturas do catálogo, para outros contextos (ex.: assistente)."""
    return sorted(Crop.objects.filter(pk__in=list(crop_ids)).values_list("name", flat=True))
