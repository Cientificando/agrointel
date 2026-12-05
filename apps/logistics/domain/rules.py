"""Regras de logística (F3.4, PRD-21.1, PRD-21.2)."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from apps.core.domain.errors import DomainError


@dataclass(frozen=True)
class FreightLeg:
    id: str
    origin: int
    destination: int
    start: date
    end: date
    cargo_kg: Decimal


def route_groups(legs: list[FreightLeg]) -> list[list[FreightLeg]]:
    """PRD-21.1: mesma origem e destino com janelas sobrepostas (sobreposição transitiva)."""
    groups: list[list[FreightLeg]] = []
    by_route: dict[tuple[int, int], list[FreightLeg]] = {}
    for leg in legs:
        by_route.setdefault((leg.origin, leg.destination), []).append(leg)
    for route in sorted(by_route):
        current: list[FreightLeg] = []
        current_end: date | None = None
        for leg in sorted(by_route[route], key=lambda item: (item.start, item.id)):
            if current and current_end is not None and leg.start <= current_end:
                current.append(leg)
                current_end = max(current_end, leg.end)
            else:
                if current:
                    groups.append(current)
                current, current_end = [leg], leg.end
        if current:
            groups.append(current)
    return groups


def ensure_valid_request(*, cargo_kg: Decimal, start: date, end: date) -> None:
    if cargo_kg is None or cargo_kg <= 0:
        raise DomainError("A carga tem de ser maior que zero.", "invalid_cargo")
    if end < start:
        raise DomainError("A data final da janela não pode ser antes da inicial.", "invalid_window")


def ensure_transporter(account_type: str) -> None:
    """PRD-21.2: só transportadores propõem."""
    if account_type != "transporter":
        raise DomainError("Só contas de transportador podem propor fretes.", "not_transporter")


def ensure_can_propose(*, status: str, requester_id, carrier_id, price_kz: Decimal) -> None:
    if status != "open":
        raise DomainError("Este pedido de frete já não está aberto.", "freight_not_open")
    if requester_id == carrier_id:
        raise DomainError("Não pode propor ao seu próprio pedido.", "own_request")
    if price_kz is None or price_kz <= 0:
        raise DomainError("O preço tem de ser maior que zero.", "invalid_price")
