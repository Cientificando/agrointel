from decimal import Decimal

import pytest

from apps.marketplace.application import services
from apps.marketplace.models import Listing, Offer
from apps.prices.domain.rules import price_per_kg
from apps.prices.models import PricePoint

pytestmark = pytest.mark.django_db


def accept(farmer, buyer, huambo, crop, unit, price, oncommit):
    listing = Listing.objects.create(
        owner=farmer, kind="product", title="L", quantity=10, unit=unit, province=huambo, crop=crop
    )
    offer = Offer.objects.create(listing=listing, author=buyer, quantity=10, price_kz=price)
    with oncommit():
        return services.accept_offer(offer, by_user=farmer)


def test_conversion_to_kg_prd_06_3():
    assert price_per_kg(Decimal("12500"), "sack50") == Decimal("250.00")
    assert price_per_kg(Decimal("300000"), "t") == Decimal("300.00")
    assert price_per_kg(Decimal("10"), "box") is None and price_per_kg(Decimal("0"), "kg") is None


def test_accepted_offer_creates_transaction_price_prd_06_3(farmer, buyer, huambo, maize, flags, oncommit):
    flags("orders_full")
    order = accept(farmer, buyer, huambo, maize, "sack50", "12500", oncommit)
    point = PricePoint.objects.get()
    assert point.source == "transaction" and point.unit == "kg" and point.price_kz == Decimal("250.00")
    assert point.crop == maize and point.province == huambo and str(order.id) in point.source_note


def test_no_price_for_units_without_mass_or_flag_off(farmer, buyer, huambo, maize, flags, oncommit):
    accept(farmer, buyer, huambo, maize, "kg", "200", oncommit)
    assert PricePoint.objects.count() == 0  # flag desligada
    flags("orders_full")
    accept(farmer, buyer, huambo, maize, "box", "900", oncommit)
    accept(farmer, buyer, huambo, None, "kg", "900", oncommit)
    assert PricePoint.objects.count() == 0


def test_same_event_does_not_duplicate(farmer, buyer, huambo, maize, flags, oncommit):
    from apps.marketplace.domain.events import OfferAccepted
    from apps.prices.application.services import record_transaction_price

    flags("orders_full")
    order = accept(farmer, buyer, huambo, maize, "kg", "200", oncommit)
    event = OfferAccepted(
        order_id=str(order.id),
        offer_id="",
        listing_id="",
        listing_title="",
        offer_author_id="",
        seller_id="",
        buyer_id="",
        crop_id=str(maize.id),
        province_id=str(huambo.id),
        quantity="10",
        unit="kg",
        unit_price_kz="200",
    )
    assert record_transaction_price(event) is None
    assert PricePoint.objects.count() == 1
