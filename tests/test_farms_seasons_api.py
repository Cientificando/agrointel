from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from apps.farms.models import Plot
from apps.geo.models import Municipality, Province
from apps.seasons.models import Season
from tests.conftest import auth

pytestmark = pytest.mark.django_db


def test_catalogs_are_public_prd_02(api):
    provinces = api.get("/api/v1/geo/provinces/").json()
    assert len(provinces) == 21
    crops = {c["code"] for c in api.get("/api/v1/farms/crops/").json()}
    assert {"milho", "feijao", "tomate", "mandioca"} <= crops


def test_create_and_isolate_farms_prd_03_1(api, farmer, other_farmer, huambo):
    auth(api, farmer)
    r = api.post("/api/v1/farms/", {"name": "Lavra do Bailundo", "province": huambo.id}, format="json")
    assert r.status_code == 201, r.content
    fid = r.json()["id"]
    auth(api, other_farmer)
    assert api.get(f"/api/v1/farms/{fid}/").status_code == 404
    assert api.get("/api/v1/farms/").json()["count"] == 0


def test_municipality_must_match_province_prd_03_3(api, farmer, huambo):
    malanje = Province.objects.get(code="malanje")
    other = Municipality.objects.create(province=malanje, name="Cacuso")
    auth(api, farmer)
    r = api.post("/api/v1/farms/", {"name": "X", "province": huambo.id, "municipality": other.id}, format="json")
    assert r.status_code == 400 and r.json()["code"] == "municipality_mismatch"


def test_plot_validation_prd_03_2(api, farmer, farm):
    auth(api, farmer)
    r = api.post("/api/v1/farms/plots/", {"farm": str(farm.id), "name": "P0", "area_ha": "0"}, format="json")
    assert r.status_code == 400
    bad_geo = {"type": "Polygon", "coordinates": [[[15.7, -12.7], [15.8, -12.7], [15.8, -12.8], [15.9, -12.9]]]}
    r = api.post(
        "/api/v1/farms/plots/",
        {"farm": str(farm.id), "name": "P1", "area_ha": "1.5", "geometry": bad_geo},
        format="json",
    )
    assert r.status_code == 400 and r.json()["code"] == "invalid_geometry"
    r = api.post("/api/v1/farms/plots/", {"farm": str(farm.id), "name": "P2", "area_ha": "1.5"}, format="json")
    assert r.status_code == 201


def test_cannot_add_plot_to_foreign_farm_rd_01(api, other_farmer, farm):
    auth(api, other_farmer)
    r = api.post("/api/v1/farms/plots/", {"farm": str(farm.id), "name": "P", "area_ha": "1"}, format="json")
    assert r.status_code == 400


def test_plot_area_db_constraint(farm):
    with pytest.raises(IntegrityError), transaction.atomic():
        Plot.objects.create(farm=farm, name="Inválida", area_ha=Decimal("0"))


def test_season_lifecycle_and_metrics_prd_03_4_to_03_7(api, farmer, plot, maize):
    auth(api, farmer)
    r = api.post(
        "/api/v1/seasons/",
        {"plot": str(plot.id), "crop": maize.id, "planting_date": "2026-11-15", "expected_harvest_date": "2026-11-01"},
        format="json",
    )
    assert r.status_code == 400 and r.json()["code"] == "invalid_dates"

    r = api.post(
        "/api/v1/seasons/", {"plot": str(plot.id), "crop": maize.id, "planting_date": "2026-11-15"}, format="json"
    )
    assert r.status_code == 201
    sid = r.json()["id"]
    assert r.json()["status"] == "planned"

    for cost in ("50000", "100000"):
        r = api.post(
            "/api/v1/seasons/activities/",
            {"season": sid, "kind": "fertilizing", "date": "2026-12-01", "cost_kz": cost},
            format="json",
        )
        assert r.status_code == 201
    assert Season.objects.get(pk=sid).status == "active"

    r = api.post(
        "/api/v1/seasons/activities/",
        {"season": sid, "kind": "other", "date": "2026-12-02", "cost_kz": "-1"},
        format="json",
    )
    assert r.status_code == 400

    r = api.post(
        f"/api/v1/seasons/{sid}/harvest/",
        {"date": "2027-03-10", "quantity_kg": "3000", "lost_kg": "600", "close": True},
        format="json",
    )
    assert r.status_code == 201
    season = Season.objects.get(pk=sid)
    assert season.status == "harvested" and str(season.closed_at) == "2027-03-10"

    m = api.get(f"/api/v1/seasons/{sid}/metrics/").json()
    assert m["yield_kg_per_ha"] == "1500.00"
    assert m["cost_per_ha_kz"] == "75000.00"
    assert m["cost_per_kg_kz"] == "50.00"
    assert m["loss_rate"] == "0.1667"


def test_no_harvest_on_lost_season_prd_03_6(api, farmer, plot, maize):
    season = Season.objects.create(plot=plot, crop=maize)
    auth(api, farmer)
    assert api.post(f"/api/v1/seasons/{season.id}/mark-lost/", {"reason": "seca"}, format="json").status_code == 200
    r = api.post(f"/api/v1/seasons/{season.id}/harvest/", {"date": "2027-03-10", "quantity_kg": "10"}, format="json")
    assert r.status_code == 400 and r.json()["code"] == "season_lost"


def test_seasons_isolated_prd_08_2(api, other_farmer, plot, maize):
    season = Season.objects.create(plot=plot, crop=maize)
    auth(api, other_farmer)
    assert api.get(f"/api/v1/seasons/{season.id}/").status_code == 404
    r = api.post("/api/v1/seasons/", {"plot": str(plot.id), "crop": maize.id}, format="json")
    assert r.status_code == 400


def test_crop_protected_while_in_use(plot, maize):
    Season.objects.create(plot=plot, crop=maize)
    with pytest.raises(ProtectedError):
        maize.delete()
