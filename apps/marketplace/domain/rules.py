"""Regras do marketplace (RD-05, RD-06, RD-07)."""

from decimal import Decimal

from apps.accounts.domain.enums import AccountType
from apps.core.domain.errors import DomainError

from .enums import ListingKind, ListingStatus, OfferStatus, OrderStatus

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


# ---------- F2.1 · encomendas completas e reputação (RD-10, RD-11, PRD-07.5, 07.7, 07.8) ----------

SELLER, BUYER = "seller", "buyer"

TRANSITIONS: dict[tuple[str, str], frozenset[str]] = {
    (OrderStatus.CONFIRMED, OrderStatus.IN_TRANSIT): frozenset({SELLER}),
    (OrderStatus.IN_TRANSIT, OrderStatus.DELIVERED): frozenset({BUYER}),
    (OrderStatus.CONFIRMED, OrderStatus.CANCELLED): frozenset({SELLER, BUYER}),
}


def ensure_transition(*, current: str, target: str, role: str | None) -> None:
    allowed = TRANSITIONS.get((current, target))
    if allowed is None:
        raise DomainError("Esta mudança de estado não é possível para a encomenda.", "invalid_transition")
    if role not in allowed:
        raise DomainError("Não pode fazer esta mudança de estado nesta encomenda.", "transition_not_allowed")


def ensure_can_review(*, status: str, role: str | None, already_reviewed: bool, rating: int) -> None:
    if role is None:
        raise DomainError("Só as partes da encomenda a podem avaliar.", "not_party")
    if status != OrderStatus.DELIVERED:
        raise DomainError("Só pode avaliar depois da entrega.", "order_not_delivered")
    if already_reviewed:
        raise DomainError("Já avaliou esta encomenda.", "already_reviewed")
    if not 1 <= rating <= 5:
        raise DomainError("A avaliação vai de 1 a 5.", "invalid_rating")


def reputation_summary(ratings: list[int], delivered: int) -> dict:
    """PRD-07.7: média (1 casa decimal) e número de encomendas entregues."""
    average = round(sum(ratings) / len(ratings), 1) if ratings else None
    return {"average": average, "reviews": len(ratings), "delivered_orders": delivered}


# ---------- F2.3 · rastreabilidade ----------

LOT_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"  # sem 0/O, 1/I/L, para ler e ditar sem erros
LOT_LENGTH = 8
VERIFIED_PRODUCER = "Produtor verificado AgroIntel"


def new_lot_code(randbelow) -> str:
    return "".join(LOT_ALPHABET[randbelow(len(LOT_ALPHABET))] for _ in range(LOT_LENGTH))


def producer_label(*, full_name: str, buyer_consent: bool) -> str:
    """PRD-10.2: o nome só com consentimento ativo; caso contrário, rótulo neutro."""
    return full_name if buyer_consent else VERIFIED_PRODUCER
