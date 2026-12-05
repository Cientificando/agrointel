from datetime import date
from decimal import Decimal

import pytest

from apps.geo.models import Province
from apps.logistics.domain.rules import FreightLeg, route_groups
from apps.logistics.models import FreightProposal, FreightRequest
from apps.marketplace.application import services as market
from apps.marketplace.models import Listing, Offer
from tests.conftest import auth, make_user

pytestmark = pytest.mark.django_db
REQ, PROP = "/api/v1/logistics/requests/", "/api/v1/logistics/proposals/"


@pytest.fixture
def transporter(db):
    return make_user(phone="+244923066666", account_type="transporter", full_name="Transportes Kwanza")


@pytest.fixture
def luanda(db):
    return Province.objects.get(code="luanda")


def freight(api, user, origin, dest, start, end, kg="1000"):
    auth(api, user)
    r = api.post(
        REQ,
        {
            "origin_province": origin.id,
            "destination_province": dest.id,
            "cargo_description": "Milho",
            "cargo_kg": kg,
            "window_start": start,
            "window_end": end,
        },
        format="json",
    )
    assert r.status_code == 201, r.content
    return r.json()["id"]


def test_route_grouping_rule_prd_21_1():
    d = date
    legs = [
        FreightLeg("a", 1, 2, d(2027, 3, 1), d(2027, 3, 5), Decimal(1)),
        FreightLeg("b", 1, 2, d(2027, 3, 4), d(2027, 3, 8), Decimal(1)),
        FreightLeg("c", 1, 2, d(2027, 3, 8), d(2027, 3, 9), Decimal(1)),  # transitivo via b
        FreightLeg("d", 1, 2, d(2027, 3, 20), d(2027, 3, 21), Decimal(1)),
        FreightLeg("e", 1, 3, d(2027, 3, 1), d(2027, 3, 5), Decimal(1)),
    ]
    assert [[leg.id for leg in g] for g in route_groups(legs)] == [["a", "b", "c"], ["d"], ["e"]]


def test_routes_endpoint_groups_open_requests_prd_21_1(api, farmer, other_farmer, transporter, huambo, luanda, flags):
    flags("logistics")
    a = freight(api, farmer, huambo, luanda, "2027-03-01", "2027-03-05", "1000")
    b = freight(api, other_farmer, huambo, luanda, "2027-03-04", "2027-03-10", "500")
    freight(api, farmer, huambo, luanda, "2027-04-01", "2027-04-02")
    auth(api, transporter)
    routes = api.get("/api/v1/logistics/routes/").json()
    assert len(routes) == 2
    assert set(routes[0]["requests"]) == {a, b} and routes[0]["total_cargo_kg"] == "1500.00"
    assert routes[0]["origin"] == "Huambo" and routes[0]["destination"] == "Luanda"
    assert api.get(f"{REQ}open/").json()["count"] == 3
    auth(api, farmer)
    assert api.get("/api/v1/logistics/routes/").status_code == 403


def test_only_transporters_propose_and_accept_flow_prd_21_2(api, farmer, buyer, transporter, huambo, luanda, flags):
    flags("logistics")
    rid = freight(api, farmer, huambo, luanda, "2027-03-01", "2027-03-05")
    auth(api, buyer)
    r = api.post(PROP, {"request": rid, "price_kz": "50000"}, format="json")
    assert r.status_code == 400 and r.json()["code"] == "not_transporter"
    other_carrier = make_user(phone="+244923055555", account_type="transporter")
    auth(api, transporter)
    pid = api.post(PROP, {"request": rid, "price_kz": "50000"}, format="json").json()["id"]
    assert api.post(PROP, {"request": rid, "price_kz": "40000"}, format="json").json()["code"] == "already_proposed"
    auth(api, other_carrier)
    api.post(PROP, {"request": rid, "price_kz": "45000"}, format="json")
    auth(api, transporter)
    assert api.post(f"{PROP}{pid}/accept/").json()["code"] == "not_owner"
    auth(api, farmer)
    assert api.post(f"{PROP}{pid}/accept/").json()["status"] == "accepted"
    assert FreightRequest.objects.get().status == "assigned"
    assert FreightProposal.objects.filter(status="declined").count() == 1
    auth(api, other_carrier)
    r = api.post(PROP, {"request": rid, "price_kz": "1"}, format="json")
    assert r.json()["code"] == "freight_not_open"


def test_validation_isolation_and_order_link(api, farmer, other_farmer, buyer, huambo, luanda, flags):
    flags("logistics")
    auth(api, farmer)
    r = api.post(
        REQ,
        {
            "origin_province": huambo.id,
            "destination_province": luanda.id,
            "cargo_description": "x",
            "cargo_kg": "10",
            "window_start": "2027-03-05",
            "window_end": "2027-03-01",
        },
        format="json",
    )
    assert r.status_code == 400 and r.json()["code"] == "invalid_window"
    listing = Listing.objects.create(owner=farmer, kind="product", title="Milho", quantity=10, province=huambo)
    order = market.accept_offer(
        Offer.objects.create(listing=listing, author=buyer, quantity=10, price_kz=1), by_user=farmer
    )
    r = api.post(
        REQ,
        {
            "origin_province": huambo.id,
            "destination_province": luanda.id,
            "cargo_description": "x",
            "cargo_kg": "10",
            "window_start": "2027-03-01",
            "window_end": "2027-03-02",
            "order": str(order.id),
        },
        format="json",
    )
    assert r.status_code == 201 and r.json()["order"] == str(order.id)
    auth(api, other_farmer)
    assert api.get(f"{REQ}{r.json()['id']}/").status_code == 404
    assert api.get(f"{REQ}open/").status_code == 403
    api.force_authenticate(user=None)
    assert api.get(REQ).status_code == 401


def test_flag_off_and_carrier_profile(api, transporter, farmer, huambo, flags):
    auth(api, transporter)
    assert api.get("/api/v1/logistics/carrier/").status_code == 404
    flags("logistics")
    r = api.put(
        "/api/v1/logistics/carrier/",
        {"vehicle": "Camião 10 t", "capacity_kg": "10000", "provinces": [huambo.id]},
        format="json",
    )
    assert r.status_code == 200 and r.json()["provinces"] == [huambo.id]
    assert api.get("/api/v1/logistics/carrier/").json()["vehicle"] == "Camião 10 t"
    auth(api, farmer)
    assert api.get("/api/v1/logistics/carrier/").status_code == 403
