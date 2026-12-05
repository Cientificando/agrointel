from datetime import date

import pytest

from apps.marketplace.models import Listing, Offer, Order
from tests.conftest import auth

pytestmark = pytest.mark.django_db

LISTINGS = "/api/v1/marketplace/listings/"
OFFERS = "/api/v1/marketplace/offers/"


def listing_data(huambo, **over):
    data = {
        "kind": "product",
        "title": "Milho seco, 2 t",
        "quantity": "2000",
        "unit": "kg",
        "price_kz": "250",
        "province": huambo.id,
    }
    data.update(over)
    return data


def test_publish_rules_prd_07_1(api, farmer, supplier, huambo):
    auth(api, supplier)
    r = api.post(LISTINGS, listing_data(huambo), format="json")
    assert r.status_code == 400 and r.json()["code"] == "kind_not_allowed"
    auth(api, farmer)
    assert api.post(LISTINGS, listing_data(huambo), format="json").status_code == 201


def test_public_feed_shows_active_only_prd_07_2(api, farmer, huambo):
    Listing.objects.create(owner=farmer, kind="product", title="Ativo", quantity=10, province=huambo)
    Listing.objects.create(owner=farmer, kind="product", title="Fechado", quantity=10, province=huambo, status="closed")
    r = api.get(LISTINGS)
    assert r.status_code == 200
    assert [x["title"] for x in r.json()["results"]] == ["Ativo"]


def test_cannot_offer_own_listing_prd_07_3(api, farmer, huambo):
    lst = Listing.objects.create(owner=farmer, kind="product", title="L", quantity=10, province=huambo)
    auth(api, farmer)
    r = api.post(OFFERS, {"listing": str(lst.id), "quantity": "5", "price_kz": "200"}, format="json")
    assert r.status_code == 400 and r.json()["code"] == "own_listing"


def test_accept_offer_creates_order_and_closes_listing_prd_07_4(api, farmer, buyer, huambo):
    lst = Listing.objects.create(owner=farmer, kind="product", title="Milho", quantity=1000, unit="kg", province=huambo)
    auth(api, buyer)
    o1 = api.post(OFFERS, {"listing": str(lst.id), "quantity": "600", "price_kz": "240"}, format="json").json()["id"]
    o2 = api.post(OFFERS, {"listing": str(lst.id), "quantity": "400", "price_kz": "235"}, format="json").json()["id"]
    o3 = api.post(OFFERS, {"listing": str(lst.id), "quantity": "100", "price_kz": "230"}, format="json").json()["id"]

    auth(api, buyer)
    assert api.post(f"{OFFERS}{o1}/accept/").status_code == 400  # só o dono aceita

    auth(api, farmer)
    r = api.post(f"{OFFERS}{o1}/accept/")
    assert r.status_code == 201
    assert r.json()["total_kz"] == "144000.00"
    order = Order.objects.get(offer_id=o1)
    assert order.seller == farmer and order.buyer == buyer

    assert api.post(f"{OFFERS}{o2}/accept/").status_code == 201
    lst.refresh_from_db()
    assert lst.status == "closed" and lst.quantity == 0
    assert Offer.objects.get(pk=o3).status == "declined"


def test_demand_listing_inverts_parties_rd_07(api, farmer, buyer, huambo):
    lst = Listing.objects.create(owner=buyer, kind="demand", title="Procuro feijão", quantity=500, province=huambo)
    auth(api, farmer)
    oid = api.post(OFFERS, {"listing": str(lst.id), "quantity": "500", "price_kz": "600"}, format="json").json()["id"]
    auth(api, buyer)
    assert api.post(f"{OFFERS}{oid}/accept/").status_code == 201
    order = Order.objects.get(offer_id=oid)
    assert order.seller == farmer and order.buyer == buyer


def test_offer_exceeding_quantity_rejected(api, farmer, buyer, huambo):
    lst = Listing.objects.create(owner=farmer, kind="product", title="T", quantity=10, province=huambo)
    offer = Offer.objects.create(listing=lst, author=buyer, quantity=20, price_kz=1)
    auth(api, farmer)
    r = api.post(f"{OFFERS}{offer.id}/accept/")
    assert r.status_code == 400 and r.json()["code"] == "quantity_exceeded"


def test_prices_record_and_summary_prd_06(api, farmer, agent, maize, huambo):
    body = {
        "crop": maize.id,
        "province": huambo.id,
        "market": "Mercado do Alemão",
        "price_kz": "250",
        "observed_on": str(date.today()),
        "source": "agent",
    }
    auth(api, farmer)
    assert api.post("/api/v1/prices/", body, format="json").status_code == 403
    auth(api, agent)
    for p in ("200", "250", "300", "400"):
        assert api.post("/api/v1/prices/", {**body, "price_kz": p}, format="json").status_code == 201
    r = api.get(f"/api/v1/prices/summary/?crop={maize.id}&province={huambo.id}")
    assert r.status_code == 200
    assert r.json() == {"count": 4, "minimum": "200.00", "median": "275.00", "maximum": "400.00"}
    r = api.post("/api/v1/prices/", {**body, "source": ""}, format="json")
    assert r.status_code == 400
