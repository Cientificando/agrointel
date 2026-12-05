"""Regras puras do caderno de campo (RD-02 a RD-04, PRD-03.4–03.7)."""

from dataclasses import asdict, dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from apps.core.domain.errors import DomainError

from .enums import CLOSED_STATUSES, SeasonStatus

TWO = Decimal("0.01")
FOUR = Decimal("0.0001")


def validate_dates(planting: date | None, expected_harvest: date | None) -> None:
    if planting and expected_harvest and expected_harvest < planting:
        raise DomainError("A colheita prevista não pode ser antes da sementeira.", "invalid_dates")


def ensure_can_harvest(status: str) -> None:
    if status == SeasonStatus.LOST:
        raise DomainError("Não é possível registar colheita numa campanha perdida.", "season_lost")


def ensure_open(status: str) -> None:
    if status in CLOSED_STATUSES:
        raise DomainError("A campanha já está encerrada.", "season_closed")


def ensure_non_negative(value: Decimal | None, field: str) -> None:
    if value is not None and value < 0:
        raise DomainError(f"O campo '{field}' não pode ser negativo.", "negative_value")


@dataclass(frozen=True)
class SeasonMetrics:
    area_ha: Decimal
    total_cost_kz: Decimal
    harvested_kg: Decimal
    lost_kg: Decimal
    yield_kg_per_ha: Decimal
    cost_per_ha_kz: Decimal
    cost_per_kg_kz: Decimal | None
    loss_rate: Decimal | None

    def as_dict(self) -> dict[str, str | None]:
        return {k: (str(v) if v is not None else None) for k, v in asdict(self).items()}


def compute_metrics(
    *, area_ha: Decimal, total_cost_kz: Decimal, harvested_kg: Decimal, lost_kg: Decimal
) -> SeasonMetrics:
    """PRD-03.7: kg/ha, Kz/ha, Kz/kg e taxa de perdas = perdas / (colhido + perdas)."""
    if area_ha <= 0:
        raise DomainError("Área inválida para cálculo.", "invalid_area")

    def q(v: Decimal) -> Decimal:
        return v.quantize(TWO, rounding=ROUND_HALF_UP)

    produced = harvested_kg + lost_kg
    return SeasonMetrics(
        area_ha=area_ha,
        total_cost_kz=q(total_cost_kz),
        harvested_kg=q(harvested_kg),
        lost_kg=q(lost_kg),
        yield_kg_per_ha=q(harvested_kg / area_ha),
        cost_per_ha_kz=q(total_cost_kz / area_ha),
        cost_per_kg_kz=q(total_cost_kz / harvested_kg) if harvested_kg else None,
        loss_rate=(lost_kg / produced).quantize(FOUR, rounding=ROUND_HALF_UP) if produced else None,
    )
