"""Rastreabilidade (F2.3, PRD-10)."""

import secrets
from dataclasses import dataclass
from datetime import date

from django.db import IntegrityError, transaction

from apps.accounts.application.services import has_active_buyer_consent
from apps.core.domain.errors import DomainError
from apps.marketplace.domain import rules
from apps.marketplace.domain.events import OfferAccepted
from apps.marketplace.infrastructure.django.models import Listing, Order, TraceLot


def create_lot_for(order: Order) -> TraceLot | None:
    """Só encomendas cujo anúncio está ligado a uma colheita têm lote. Idempotente."""
    listing = Listing.all_objects.filter(pk=order.offer.listing_id).only("harvest_id").first()
    if listing is None or listing.harvest_id is None:
        return None
    existing = TraceLot.objects.filter(order=order).first()
    if existing is not None:
        return existing
    for _ in range(5):
        try:
            with transaction.atomic():
                return TraceLot.objects.create(
                    order=order, harvest_id=listing.harvest_id, code=rules.new_lot_code(secrets.randbelow)
                )
        except IntegrityError:  # pragma: no cover - colisão de código, muito improvável
            continue
    raise DomainError("Não foi possível gerar o código do lote.", "lot_code_collision")  # pragma: no cover


def on_offer_accepted(event: OfferAccepted) -> None:
    order = Order.objects.select_related("offer").filter(pk=event.order_id).first()
    if order is not None:
        create_lot_for(order)


@dataclass(frozen=True)
class LotView:
    code: str
    crop: str
    province: str
    harvest_month: date
    producer: str


def public_view(code: str) -> LotView:
    """Dados públicos do lote. O consentimento é verificado em cada pedido (PRD-10.2)."""
    lot = (
        TraceLot.objects.select_related(
            "harvest__season__crop", "harvest__season__plot__farm__province", "harvest__season__plot__farm__owner"
        )
        .filter(code=code.upper())
        .first()
    )
    if lot is None:
        raise DomainError("Lote não encontrado.", "lot_not_found")
    season = lot.harvest.season
    farm = season.plot.farm
    producer = farm.owner
    return LotView(
        code=lot.code,
        crop=season.crop.name,
        province=farm.province.name,
        harvest_month=lot.harvest.date.replace(day=1),
        producer=rules.producer_label(
            full_name=producer.full_name, buyer_consent=has_active_buyer_consent(producer.pk)
        ),
    )
