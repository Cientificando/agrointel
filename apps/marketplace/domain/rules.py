"""Regras do marketplace (RD-05, RD-06, RD-07)."""

from decimal import Decimal

from apps.accounts.domain.enums import AccountType
from apps.core.domain.errors import DomainError

from .enums import ListingKind, ListingStatus, OfferStatus

ALLOWED_PUBLISHERS: dict[str, frozenset[str]] = {
    ListingKind.PRODUCT: frozenset({AccountType.FARMER, AccountType.COOPERATIVE}),
    ListingKind.INPUT: frozenset({AccountType.SUPPLIER}),
    ListingKind.DEMAND: frozenset({AccountType.BUYER, AccountType.COOPERATIVE}),
}


def ensure_can_publish(kind: str, account_type: str) -> None:
    if account_type not in ALLOWED_PUBLISHERS[kind]:
        raise DomainError("O seu tipo de conta não pode publicar este tipo de anúncio.", "kind_not_allowed")


def ensure_positive(value: Decimal, field: str) -> None:
    if value is None or value <= 0:
        raise DomainError(f"O campo '{field}' tem de ser maior que zero.", "non_positive")


def ensure_can_offer(*, listing_owner_id, listing_status: str, author_id) -> None:
    if listing_owner_id == author_id:
        raise DomainError("Não pode fazer propostas ao seu próprio anúncio.", "own_listing")
    if listing_status != ListingStatus.ACTIVE:
        raise DomainError("O anúncio não está ativo.", "listing_inactive")


def ensure_can_accept(
    *, listing_owner_id, by_user_id, listing_status: str, offer_status: str, offer_qty: Decimal, available: Decimal
) -> None:
    if listing_owner_id != by_user_id:
        raise DomainError("Só o dono do anúncio pode aceitar propostas.", "not_owner")
    if listing_status != ListingStatus.ACTIVE:
        raise DomainError("O anúncio já não está ativo.", "listing_inactive")
    if offer_status != OfferStatus.PENDING:
        raise DomainError("A proposta já não está pendente.", "offer_not_pending")
    if offer_qty > available:
        raise DomainError("A quantidade proposta excede a disponível.", "quantity_exceeded")


def parties(kind: str, *, listing_owner, offer_author):
    """RD-07: devolve (vendedor, comprador)."""
    if kind == ListingKind.DEMAND:
        return offer_author, listing_owner
    return listing_owner, offer_author


def ensure_verified(phone_verified: bool) -> None:
    """PRD-01.4: só contas com telefone verificado publicam anúncios."""
    if not phone_verified:
        raise DomainError("Confirme o seu número de telefone antes de publicar anúncios.", "phone_not_verified")
