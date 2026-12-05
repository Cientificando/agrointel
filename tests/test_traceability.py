from datetime import date

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Consent
from apps.marketplace.application import services
from apps.marketplace.application.traceability import create_lot_for
from apps.marketplace.domain import rules
from apps.marketplace.models import Listing, Offer, TraceLot
from apps.seasons.models import Harvest, Season

pytestmark = pytest.mark.django_db


@pytest.fixture
def lot(farmer, buyer, plot, maize, huambo, oncommit):
    season = Season.objects.create(plot=plot, crop=maize, status="active")
    harvest = Harvest.objects.create(season=season, date=date(2027, 3, 14), quantity_kg=1000)
    listing = Listing.objects.create(
        owner=farmer, kind="product", title="Milho", quantity=1000, province=huambo, harvest=harvest
    )
    offer = Offer.objects.create(listing=listing, author=buyer, quantity=500, price_kz=200)
    with oncommit():
        order = services.accept_offer(offer, by_user=farmer)
    return TraceLot.objects.get(order=order)


def test_lot_code_generated_for_order_with_harvest_prd_10_1(lot):
    assert len(lot.code) == 8 and set(lot.code) <= set(rules.LOT_ALPHABET)
    assert create_lot_for(lot.order) == lot  # idempotente


def test_order_without_harvest_has_no_lot(farmer, buyer, huambo, oncommit):
    listing = Listing.objects.create(owner=farmer, kind="product", title="X", quantity=10, province=huambo)
    offer = Offer.objects.create(listing=listing, author=buyer, quantity=10, price_kz=1)
    with oncommit():
        order = services.accept_offer(offer, by_user=farmer)
    assert not TraceLot.objects.filter(order=order).exists()


def test_public_page_flag_off_is_404_prd_08_6(client, lot):
    assert client.get(reverse("web:trace", args=[lot.code])).status_code == 404


def test_public_page_and_consent_checked_each_view_prd_10_1_prd_10_2(client, lot, farmer, flags):
    flags("traceability")
    url = reverse("web:trace", args=[lot.code])
    body = client.get(url).content.decode()
    assert "Milho" in body and "Huambo" in body and "Março de 2027" in body
    assert rules.VERIFIED_PRODUCER in body and farmer.full_name not in body
    consent = Consent.objects.create(user=farmer, scope="buyer")
    assert farmer.full_name in client.get(url).content.decode()
    consent.revoked_at = timezone.now()
    consent.save()
    assert farmer.full_name not in client.get(url).content.decode()
    assert client.get(url.lower()).status_code == 200  # código insensível a maiúsculas
    assert client.get(reverse("web:trace", args=["NAOEXISTE"])).status_code == 404


def test_qr_code_svg_prd_10_1(client, lot, flags):
    flags("traceability")
    r = client.get(reverse("web:trace-qr", args=[lot.code]))
    assert r.status_code == 200 and r["Content-Type"] == "image/svg+xml" and b"<svg" in r.content
