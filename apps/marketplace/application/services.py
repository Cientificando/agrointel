"""Casos de uso do marketplace (PRD-07)."""

from django.db import transaction

from apps.core.application.events import publish
from apps.core.domain.errors import DomainError
from apps.marketplace.domain import rules
from apps.marketplace.domain.enums import ListingStatus, OfferStatus
from apps.marketplace.domain.events import OfferAccepted
from apps.marketplace.infrastructure.django.models import Listing, Offer, Order


@transaction.atomic
def publish_listing(*, owner, **data) -> Listing:
    rules.ensure_verified(owner.phone_verified)
    rules.ensure_can_publish(data["kind"], owner.account_type)
    rules.ensure_positive(data["quantity"], "quantidade")
    harvest = data.get("harvest")
    if harvest is not None and harvest.owner_id != owner.id:
        raise DomainError("Colheita inválida.", "not_owner")
    return Listing.objects.create(owner=owner, created_by=owner, **data)


@transaction.atomic
def update_listing(listing: Listing, **data) -> Listing:
    data.pop("kind", None)  # o tipo de anúncio não muda depois de publicado
    for key, value in data.items():
        setattr(listing, key, value)
    rules.ensure_positive(listing.quantity, "quantidade")
    listing.save()
    return listing


@transaction.atomic
def make_offer(*, author, listing: Listing, **data) -> Offer:
    rules.ensure_can_offer(listing_owner_id=listing.owner_id, listing_status=listing.status, author_id=author.id)
    rules.ensure_positive(data["quantity"], "quantidade")
    return Offer.objects.create(author=author, listing=listing, **data)


@transaction.atomic
def accept_offer(offer: Offer, *, by_user) -> Order:
    """RD-06 / RD-07: cria a encomenda e atualiza o anúncio sob bloqueio."""
    listing = Listing.objects.select_for_update().select_related("owner").get(pk=offer.listing_id)
    offer = Offer.objects.select_for_update().select_related("author").get(pk=offer.pk)
    rules.ensure_can_accept(
        listing_owner_id=listing.owner_id,
        by_user_id=by_user.id,
        listing_status=listing.status,
        offer_status=offer.status,
        offer_qty=offer.quantity,
        available=listing.quantity,
    )
    seller, buyer = rules.parties(listing.kind, listing_owner=listing.owner, offer_author=offer.author)
    offer.status = OfferStatus.ACCEPTED.value
    offer.save(update_fields=["status", "updated_at"])
    order = Order.objects.create(
        offer=offer,
        seller=seller,
        buyer=buyer,
        quantity=offer.quantity,
        unit=listing.unit,
        unit_price_kz=offer.price_kz,
    )
    listing.quantity -= offer.quantity
    if listing.quantity <= 0:
        listing.status = ListingStatus.CLOSED.value
        listing.offers.filter(status=OfferStatus.PENDING.value).update(status=OfferStatus.DECLINED.value)
    listing.save(update_fields=["quantity", "status", "updated_at"])
    publish(
        OfferAccepted(
            order_id=str(order.pk),
            offer_id=str(offer.pk),
            listing_id=str(listing.pk),
            listing_title=listing.title,
            offer_author_id=str(offer.author_id),
            seller_id=str(seller.pk),
            buyer_id=str(buyer.pk),
            crop_id=str(listing.crop_id) if listing.crop_id else None,
            province_id=str(listing.province_id),
            quantity=str(order.quantity),
            unit=order.unit,
            unit_price_kz=str(order.unit_price_kz),
        )
    )
    return order


@transaction.atomic
def decline_offer(offer: Offer, *, by_user) -> Offer:
    if offer.listing.owner_id != by_user.id:
        raise DomainError("Só o dono do anúncio pode recusar propostas.", "not_owner")
    if offer.status != OfferStatus.PENDING:
        raise DomainError("A proposta já não está pendente.", "offer_not_pending")
    offer.status = OfferStatus.DECLINED.value
    offer.save(update_fields=["status", "updated_at"])
    return offer
