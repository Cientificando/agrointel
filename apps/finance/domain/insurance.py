"""Seguro paramétrico de défice de chuva (F3.3, PRD-20.1). Regras puras e explícitas."""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from apps.core.domain.errors import DomainError

CENT = Decimal("0.01")


@dataclass(frozen=True)
class ProductTerms:
    window_days: int
    expected_rain_mm: Decimal
    deficit_trigger_pct: Decimal
    payout_pct: Decimal
    premium_rate_pct: Decimal


def validate_terms(t: ProductTerms) -> None:
    if t.window_days <= 0 or t.expected_rain_mm <= 0:
        raise DomainError("A janela e a chuva de referência têm de ser maiores que zero.", "invalid_terms")
    for value in (t.deficit_trigger_pct, t.payout_pct, t.premium_rate_pct):
        if not Decimal("0") < value <= Decimal("100"):
            raise DomainError("As percentagens têm de estar entre 0 e 100.", "invalid_terms")


def premium(terms: ProductTerms, insured_kz: Decimal) -> Decimal:
    if insured_kz <= 0:
        raise DomainError("O valor seguro tem de ser maior que zero.", "invalid_amount")
    return (insured_kz * terms.premium_rate_pct / 100).quantize(CENT, rounding=ROUND_HALF_UP)


def trigger_threshold_mm(terms: ProductTerms) -> Decimal:
    return (terms.expected_rain_mm * (1 - terms.deficit_trigger_pct / 100)).quantize(CENT, rounding=ROUND_HALF_UP)


def evaluate(terms: ProductTerms, observed_mm: Decimal, insured_kz: Decimal) -> dict | None:
    """Dispara quando a chuva acumulada na janela fica abaixo do limiar. Devolve os dados do pedido ou None."""
    threshold = trigger_threshold_mm(terms)
    if observed_mm >= threshold:
        return None
    deficit = ((terms.expected_rain_mm - observed_mm) / terms.expected_rain_mm * 100).quantize(CENT)
    return {
        "observed_mm": str(observed_mm.quantize(CENT)),
        "expected_mm": str(terms.expected_rain_mm),
        "threshold_mm": str(threshold),
        "deficit_pct": str(deficit),
        "payout_kz": str((insured_kz * terms.payout_pct / 100).quantize(CENT, rounding=ROUND_HALF_UP)),
    }
