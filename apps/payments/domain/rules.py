"""Regras de pagamento (PRD-09)."""

from decimal import ROUND_HALF_UP, Decimal

from apps.core.domain.errors import DomainError

CENT = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def ensure_payable(*, is_buyer: bool, order_status: str, already_paid: bool) -> None:
    if not is_buyer:
        raise DomainError("Só o comprador pode pagar esta encomenda.", "not_buyer")
    if order_status == "cancelled":
        raise DomainError("A encomenda foi cancelada.", "order_cancelled")
    if already_paid:
        raise DomainError("Esta encomenda já está paga.", "already_paid")


def amount_matches(expected: Decimal, received: Decimal) -> bool:
    """PRD-09.3: o valor pago tem de ser exatamente o total (ao cêntimo)."""
    return money(expected) == money(received)
