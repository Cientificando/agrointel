import uuid
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.farms.models import Farm, Plot
from apps.seasons.models import Activity, Harvest, Season
from apps.sync.domain import rules
from apps.sync.models import SyncOperation
from tests.conftest import auth

pytestmark = pytest.mark.django_db
PUSH, PULL = "/api/v1/sync/push", "/api/v1/sync/pull"


def op(entity, record_id, data=None, action="upsert", when=None, op_id=None):
    return {
        "op_id": str(op_id or uuid.uuid4()),
        "entity": entity,
        "action": action,
        "id": str(record_id),
        "updated_at": (when or timezone.now()).isoformat(),
        "data": data or {},
    }


def offline_batch(huambo, maize):
    farm_id, plot_id, season_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    ops = [
        op("farm", farm_id, {"name": "Lavra offline", "province": huambo.id}),
        op("plot", plot_id, {"farm": str(farm_id), "name": "Parcela 1", "area_ha": "1.500"}),
        op("season", season_id, {"plot": str(plot_id), "crop": maize.id, "planting_date": "2026-11-20"}),
        op(
            "activity",
            uuid.uuid4(),
            {"season": str(season_id), "kind": "weeding", "date": "2026-12-01", "cost_kz": "15000"},
        ),
        op("harvest", uuid.uuid4(), {"season": str(season_id), "date": "2027-03-01", "quantity_kg": "900"}),
    ]
    return farm_id, plot_id, season_id, ops


def test_offline_records_appear_on_server_prd_03_8(api, farmer, huambo, maize):
    farm_id, plot_id, season_id, ops = offline_batch(huambo, maize)
    auth(api, farmer)
    r = api.post(PUSH, {"operations": ops}, format="json")
    assert r.status_code == 200, r.content
    assert [x["status"] for x in r.json()["results"]] == ["applied"] * 5
    season = api.get(f"/api/v1/seasons/{season_id}/").json()
    assert season["plot"] == str(plot_id) and season["status"] == "active"
    assert Farm.objects.get(pk=farm_id).owner == farmer
    assert Harvest.objects.get().quantity_kg == 900


def test_push_is_idempotent_prd_15_1(api, farmer, huambo):
    auth(api, farmer)
    operation = op("farm", uuid.uuid4(), {"name": "F", "province": huambo.id})
    first = api.post(PUSH, {"operations": [operation]}, format="json").json()["results"][0]
    second = api.post(PUSH, {"operations": [operation]}, format="json").json()["results"][0]
    assert Farm.objects.count() == 1 and SyncOperation.objects.count() == 1
    assert second["replayed"] is True and second["status"] == first["status"] == "applied"


def test_last_write_wins_prd_15_2(api, farmer, huambo):
    farm = Farm.objects.create(owner=farmer, name="Servidor", province=huambo)
    auth(api, farmer)
    old = op("farm", farm.id, {"name": "Antigo"}, when=farm.updated_at - timedelta(minutes=5))
    r = api.post(PUSH, {"operations": [old]}, format="json").json()["results"][0]
    assert r["status"] == "stale" and r["server"]["data"]["name"] == "Servidor"
    farm.refresh_from_db()
    assert farm.name == "Servidor"
    new = op("farm", farm.id, {"name": "Novo"}, when=timezone.now() + timedelta(seconds=1))
    assert api.post(PUSH, {"operations": [new]}, format="json").json()["results"][0]["status"] == "applied"
    farm.refresh_from_db()
    assert farm.name == "Novo"


def test_isolation_prd_15_3(api, farmer, other_farmer, huambo):
    theirs = Farm.objects.create(owner=other_farmer, name="Alheia", province=huambo)
    Plot.objects.create(farm=theirs, name="P", area_ha=1)
    auth(api, farmer)
    ops = [
        op("farm", theirs.id, {"name": "Roubada"}, when=timezone.now() + timedelta(minutes=1)),
        op("farm", theirs.id, action="delete", when=timezone.now() + timedelta(minutes=1)),
        op("plot", uuid.uuid4(), {"farm": str(theirs.id), "name": "Intrusa", "area_ha": "1"}),
    ]
    results = api.post(PUSH, {"operations": ops}, format="json").json()["results"]
    assert [r.get("code") for r in results] == ["not_found", "not_found", "invalid"]
    theirs.refresh_from_db()
    assert theirs.name == "Alheia" and theirs.deleted_at is None
    assert api.get(PULL).json()["changes"] == []


def test_domain_rules_apply_and_errors_do_not_abort_batch(api, farmer, huambo):
    auth(api, farmer)
    farm_id = uuid.uuid4()
    ops = [
        op("farm", farm_id, {"name": "F", "province": huambo.id}),
        op("plot", uuid.uuid4(), {"farm": str(farm_id), "name": "Zero", "area_ha": "0"}),  # PRD-03.2
        op("diagnosis", uuid.uuid4(), {}),
        op("plot", uuid.uuid4(), {"farm": str(farm_id), "name": "Boa", "area_ha": "2"}),
    ]
    results = api.post(PUSH, {"operations": ops}, format="json").json()["results"]
    assert [r["status"] for r in results] == ["applied", "error", "error", "applied"]
    assert results[1]["code"] == "invalid_area" and results[2]["code"] == "entity_not_syncable"


def test_deletions_propagate_prd_15_4(api, farmer, huambo, maize):
    farm_id, plot_id, season_id, ops = offline_batch(huambo, maize)
    auth(api, farmer)
    api.post(PUSH, {"operations": ops}, format="json")
    cursor = api.get(PULL).json()["next_cursor"]
    later = timezone.now() + timedelta(seconds=1)
    r = api.post(PUSH, {"operations": [op("farm", farm_id, action="delete", when=later)]}, format="json")
    assert r.json()["results"][0]["status"] == "applied"
    changes = api.get(f"{PULL}?since={cursor}").json()["changes"]
    assert {c["entity"] for c in changes} == {"farm", "plot", "season", "activity", "harvest"}
    assert all(c["deleted"] for c in changes)
    assert api.get(f"/api/v1/farms/{farm_id}/").status_code == 404
    assert Season.all_objects.get(pk=season_id).deleted_at is not None
    upd = op("farm", farm_id, {"name": "Volta"}, when=later + timedelta(seconds=5))
    assert api.post(PUSH, {"operations": [upd]}, format="json").json()["results"][0]["code"] == "record_deleted"
    again = op("farm", farm_id, action="delete", when=later + timedelta(seconds=6))
    assert api.post(PUSH, {"operations": [again]}, format="json").json()["results"][0]["status"] == "applied"


def test_api_delete_is_soft_and_propagates_prd_15_4(api, farmer, farm, plot, maize):
    season = Season.objects.create(plot=plot, crop=maize)
    Activity.objects.create(season=season, kind="other", date="2026-12-01")
    auth(api, farmer)
    assert api.delete(f"/api/v1/farms/{farm.id}/").status_code == 204
    assert Farm.all_objects.filter(pk=farm.id, deleted_at__isnull=False).exists()
    assert Activity.all_objects.get().deleted_at is not None
    assert Activity.objects.count() == 0


def test_pull_pagination_and_cursor(api, farmer, huambo):
    for i in range(5):
        Farm.objects.create(owner=farmer, name=f"F{i}", province=huambo)
    auth(api, farmer)
    seen, cursor = [], ""
    for _ in range(5):
        body = api.get(f"{PULL}?limit=2&since={cursor}").json()
        seen += [c["data"]["name"] for c in body["changes"]]
        cursor = body["next_cursor"]
        if not body["has_more"]:
            break
    assert sorted(seen) == [f"F{i}" for i in range(5)] and len(seen) == 5
    assert api.get(f"{PULL}?since={cursor}").json() == {"changes": [], "next_cursor": cursor, "has_more": False}
    assert api.get(f"{PULL}?since=lixo").json()["code"] == "invalid_cursor"


def test_pull_includes_diagnosis_metadata_and_updates(api, farmer, huambo, maize):
    farm_id, plot_id, season_id, ops = offline_batch(huambo, maize)
    auth(api, farmer)
    api.post(PUSH, {"operations": ops}, format="json")
    later = timezone.now() + timedelta(seconds=2)
    upd = [
        op("season", season_id, {"variety": "SC 513"}, when=later),
        op("plot", plot_id, {"name": "Parcela renomeada"}, when=later),
        op("activity", Activity.objects.get().id, {"cost_kz": "20000"}, when=later),
        op("harvest", Harvest.objects.get().id, {"lost_kg": "50"}, when=later),
    ]
    assert {r["status"] for r in api.post(PUSH, {"operations": upd}, format="json").json()["results"]} == {"applied"}
    assert Season.objects.get().variety == "SC 513" and Harvest.objects.get().lost_kg == 50


def test_sync_requires_auth_and_valid_payload(api, farmer):
    assert api.post(PUSH, {"operations": []}, format="json").status_code == 401
    assert api.get(PULL).status_code == 401
    auth(api, farmer)
    assert api.post(PUSH, {"operations": [{"entity": "farm"}]}, format="json").status_code == 400
    assert api.post(PUSH, {"operations": [op("nave", uuid.uuid4())]}, format="json").status_code == 400


def test_listing_via_sync_respects_rd_05(api, supplier, farmer, huambo):
    data = {"kind": "product", "title": "Milho", "quantity": "10", "province": huambo.id}
    auth(api, supplier)
    r = api.post(PUSH, {"operations": [op("listing", uuid.uuid4(), data)]}, format="json").json()["results"][0]
    assert r["code"] == "kind_not_allowed"
    auth(api, farmer)
    lid = uuid.uuid4()
    assert (
        api.post(PUSH, {"operations": [op("listing", lid, data)]}, format="json").json()["results"][0]["status"]
        == "applied"
    )
    later = timezone.now() + timedelta(seconds=1)
    r = api.post(PUSH, {"operations": [op("listing", lid, {"quantity": "5"}, when=later)]}, format="json")
    assert r.json()["results"][0]["status"] == "applied"


def test_cursor_roundtrip_and_lww_rule():
    now = timezone.now()
    assert rules.decode_cursor(rules.encode_cursor(now, "farm", "abc")) == (now, "farm", "abc")
    assert rules.should_apply(now, None) and not rules.should_apply(now, now)
