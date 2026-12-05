import csv
import io
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import Membership, Organization
from apps.dashboards.domain.rules import suppress_small_groups
from apps.farms.models import Farm, Plot
from apps.geo.models import Province
from apps.marketplace.application import services as market
from apps.marketplace.models import Listing, Offer
from apps.seasons.models import Harvest, Season
from apps.subscriptions.models import Plan, Subscription
from tests.conftest import auth, make_user

pytestmark = pytest.mark.django_db
D = "/api/v1/dashboards/"


def entitle(user, plan_code):
    Subscription.objects.create(
        user=user,
        plan=Plan.objects.get(code=plan_code),
        status="active",
        starts_at=timezone.now(),
        ends_at=timezone.now() + timedelta(days=30),
    )


def producers(n, province, crop, start=100):
    for i in range(n):
        user = make_user(phone=f"+2449230{start + i:05d}")
        farm = Farm.objects.create(owner=user, name=f"F{i}", province=province)
        season = Season.objects.create(
            plot=Plot.objects.create(farm=farm, name="P", area_ha=1), crop=crop, status="active"
        )
        Harvest.objects.create(season=season, date="2027-03-01", quantity_kg=100)


def test_k_anonymity_suppresses_groups_under_10_prd_12_1(api, flags, maize, huambo):
    flags("dashboards")
    benguela = Province.objects.get(code="benguela")
    producers(10, huambo, maize)
    producers(9, benguela, maize, start=500)
    staff = make_user(phone="+244923099999", is_staff=True)
    auth(api, staff)
    body = api.get(f"{D}institutional/").json()
    assert body["min_group_size"] == 10 and body["suppressed_groups"] == 1
    assert body["rows"] == [
        {"province": "Huambo", "crop": "Milho", "producers": 10, "active_seasons": 10, "harvested_kg": "1000.00"}
    ]
    assert suppress_small_groups([{"producers": 9}]) == ([], 1)


def test_institutional_csv_and_permissions_prd_12_2(api, flags, farmer, maize, huambo):
    flags("dashboards")
    producers(10, huambo, maize)
    auth(api, farmer)
    assert api.get(f"{D}institutional/").status_code == 403
    auth(api, make_user(phone="+244923088888", account_type="financial"))
    r = api.get(f"{D}institutional/?export=csv")
    assert r.status_code == 200 and r["Content-Type"].startswith("text/csv")
    rows = list(csv.DictReader(io.StringIO(r.content.decode())))
    assert rows == [
        {"province": "Huambo", "crop": "Milho", "producers": "10", "active_seasons": "10", "harvested_kg": "1000.00"}
    ]


def test_flag_off_and_paid_features_prd_08_6_prd_11_2(api, flags, farmer):
    auth(api, farmer)
    assert api.get(f"{D}cooperative/").status_code == 404
    flags("dashboards")
    assert api.get(f"{D}cooperative/").status_code == 402
    assert api.get(f"{D}buyer/").status_code == 402
    api.force_authenticate(user=None)
    assert api.get(f"{D}cooperative/").status_code == 401


def test_cooperative_dashboard(api, flags, farmer, other_farmer, maize, plot):
    flags("dashboards")
    admin = make_user(phone="+244923077777", account_type="cooperative")
    coop = Organization.objects.create(name="Coop Esperança", kind="cooperative")
    Membership.objects.create(user=admin, organization=coop, role="admin")
    Membership.objects.create(user=farmer, organization=coop)
    season = Season.objects.create(plot=plot, crop=maize, status="harvested")
    Harvest.objects.create(season=season, date="2027-03-01", quantity_kg=800, lost_kg=50)
    entitle(admin, "pro")
    entitle(other_farmer, "pro")
    auth(api, admin)
    body = api.get(f"{D}cooperative/").json()
    assert body["members"] == 2
    assert body["production"] == [{"crop": "Milho", "harvested_kg": "800.00", "lost_kg": "50.00"}]
    assert body["seasons_by_status"] == [{"status": "harvested", "seasons": 1}]
    assert "Milho,800.00,50.00" in api.get(f"{D}cooperative/?export=csv").content.decode()
    auth(api, other_farmer)
    r = api.get(f"{D}cooperative/")
    assert r.status_code == 400 and r.json()["code"] == "not_cooperative_admin"


def test_buyer_dashboard(api, flags, farmer, buyer, huambo):
    flags("dashboards")
    entitle(buyer, "business")
    listing = Listing.objects.create(owner=farmer, kind="product", title="Milho", quantity=100, province=huambo)
    market.accept_offer(Offer.objects.create(listing=listing, author=buyer, quantity=40, price_kz=250), by_user=farmer)
    auth(api, buyer)
    body = api.get(f"{D}buyer/").json()
    assert body["orders_by_status"] == [{"status": "confirmed", "orders": 1}]
    assert body["suppliers"] == [{"supplier": farmer.full_name, "orders": 1, "total_kz": "10000.00"}]
    assert "10000.00" in api.get(f"{D}buyer/?export=csv").content.decode()
