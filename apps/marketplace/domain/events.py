"""Eventos do comércio (AG-01 §4)."""

from dataclasses import dataclass

from apps.core.domain.events import DomainEvent


@dataclass(frozen=True)
class OfferAccepted(DomainEvent):
    order_id: str
    offer_id: str
    listing_id: str
    listing_title: str
    offer_author_id: str
    seller_id: str
    buyer_id: str
    crop_id: str | None
    province_id: str
    quantity: str
    unit: str
    unit_price_kz: str


@dataclass(frozen=True)
class OrderDelivered(DomainEvent):
    order_id: str
    seller_id: str
    buyer_id: str
