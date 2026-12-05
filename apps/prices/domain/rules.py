"""Resumo de preços (PRD-06.2) — função pura sobre uma lista de valores."""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from statistics import median

from apps.core.domain.errors import DomainError


@dataclass(frozen=True)
class PriceSummary:
    count: int
    minimum: Decimal | None
    median: Decimal | None
    maximum: Decimal | None


def summarize(prices: list[Decimal]) -> PriceSummary:
    if not prices:
        return PriceSummary(count=0, minimum=None, median=None, maximum=None)
    med = Decimal(str(median(prices))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return PriceSummary(count=len(prices), minimum=min(prices), median=med, maximum=max(prices))


def ensure_valid_price(price_kz: Decimal | None, source: str) -> None:
    if price_kz is None or price_kz <= 0:
        raise DomainError("O preço tem de ser maior que zero.", "invalid_price")
    if not source:
        raise DomainError("Cada preço tem de indicar a fonte.", "missing_source")


# F2.5 · preços das transações (PRD-06.3)
KG_PER_UNIT: dict[str, Decimal] = {"kg": Decimal("1"), "t": Decimal("1000"), "sack50": Decimal("50")}


def price_per_kg(unit_price_kz: Decimal, unit: str) -> Decimal | None:
    """Converte o preço por unidade em Kz/kg; None quando a unidade não tem massa fixa."""
    factor = KG_PER_UNIT.get(unit)
    if factor is None or unit_price_kz <= 0:
        return None
    return (unit_price_kz / factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
