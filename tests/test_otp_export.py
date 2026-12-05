import io
import re
import zipfile
from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.accounts.application import services as account_services
from apps.accounts.models import PhoneOTP
from apps.messaging.infrastructure.gateways import FakeSmsGateway
from apps.seasons.models import Harvest, Season
from apps.sync.application import exports
from apps.sync.models import DataExport
from tests.conftest import auth, make_user

pytestmark = pytest.mark.django_db
REQ, VER = "/api/v1/accounts/otp/request/", "/api/v1/accounts/otp/verify/"


@pytest.fixture
def unverified(db):
    return make_user(phone="+244923000050", phone_verified_at=None)


def last_code() -> str:
    return re.search(r"\b(\d{6})\b", FakeSmsGateway.outbox[-1]["text"]).group(1)


def test_unverified_account_cannot_publish_prd_01_4(api, unverified, huambo):
    auth(api, unverified)
    data = {"kind": "product", "title": "Milho", "quantity": "10", "province": huambo.id}
    r = api.post("/api/v1/marketplace/listings/", data, format="json")
    assert r.status_code == 400 and r.json()["code"] == "phone_not_verified"


def test_otp_flow_verifies_phone_prd_01_4(api, unverified, huambo):
    auth(api, unverified)
    r = api.post(REQ)
    assert r.status_code == 202 and r.json()["expires_in"] == 600
    code = last_code()
    assert FakeSmsGateway.outbox[-1]["to"] == unverified.phone
    otp = PhoneOTP.objects.get()
    assert code not in otp.code_hash and len(otp.code_hash) == 64  # só o HMAC
    assert (otp.expires_at - otp.created_at) == timedelta(minutes=10) or abs(
        (otp.expires_at - otp.created_at).total_seconds() - 600
    ) < 1
    r = api.post(VER, {"code": code}, format="json")
    assert r.status_code == 200 and r.json()["phone_verified"] is True
    data = {"kind": "product", "title": "Milho", "quantity": "10", "province": huambo.id}
    assert api.post("/api/v1/marketplace/listings/", data, format="json").status_code == 201
    assert api.post(VER, {"code": code}, format="json").json()["code"] == "otp_missing"  # uso único


def test_otp_wrong_code_and_max_5_attempts_prd_01_4(api, unverified):
    auth(api, unverified)
    api.post(REQ)
    code = last_code()
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        assert api.post(VER, {"code": wrong}, format="json").json()["code"] == "otp_invalid"
    assert api.post(VER, {"code": code}, format="json").json()["code"] == "otp_attempts_exceeded"
    assert api.post(VER, {"code": "12a"}, format="json").status_code == 400


def test_otp_expires_after_10_minutes_prd_01_4(api, unverified):
    auth(api, unverified)
    api.post(REQ)
    PhoneOTP.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    assert api.post(VER, {"code": last_code()}, format="json").json()["code"] == "otp_expired"


def test_otp_request_rate_limited_prd_01_4(api, unverified):
    auth(api, unverified)
    for _ in range(3):
        assert api.post(REQ).status_code == 202
    r = api.post(REQ)
    assert r.status_code == 429 and r.json()["code"] == "otp_rate_limited"
    assert PhoneOTP.objects.filter(consumed_at__isnull=True).count() == 1  # só o último fica ativo


def test_otp_requires_auth_and_sms_failure_is_sanitized(api, unverified, monkeypatch):
    assert api.post(REQ).status_code == 401
    from apps.messaging.domain.ports import GatewayError

    class Down:
        def send_sms(self, *, to, text):
            raise GatewayError("HTTP 500 token=abc")

    monkeypatch.setattr("apps.messaging.application.services.get_sms_gateway", lambda: Down())
    auth(api, unverified)
    r = api.post(REQ)
    assert r.status_code == 400 and r.json()["code"] == "sms_failed" and "abc" not in r.json()["detail"]


def test_verify_without_code_requested(unverified):
    with pytest.raises(Exception) as exc:
        account_services.verify_otp(unverified, "123456")
    assert getattr(exc.value, "code", "") == "otp_missing"


# ---------- PRD-01.7 · exportação ----------


@pytest.fixture
def private_root(settings, tmp_path):
    settings.PRIVATE_STORAGE_ROOT = str(tmp_path / "private")
    settings.MEDIA_ROOT = tmp_path / "media"


def test_export_contains_own_data_only_prd_01_7(api, farmer, other_farmer, plot, maize, huambo, private_root, oncommit):
    season = Season.objects.create(plot=plot, crop=maize, status="active")
    Harvest.objects.create(season=season, date="2027-03-01", quantity_kg=Decimal("750"))
    other_farm = other_farmer.farms.create(name="Alheia", province=huambo)
    auth(api, farmer)
    with oncommit():
        r = api.post("/api/v1/exports/")
    assert r.status_code == 202
    body = api.get(f"/api/v1/exports/{r.json()['id']}/").json()
    assert body["status"] == "ready" and body["download_url"]
    api.force_authenticate(user=None)
    download = api.get(body["download_url"])
    assert download.status_code == 200
    archive = zipfile.ZipFile(io.BytesIO(b"".join(download.streaming_content)))
    assert {"data.json", "farm.csv", "season.csv", "harvest.csv"} <= set(archive.namelist())
    data = archive.read("data.json").decode()
    assert "Fazenda Esperança" in data and "750.00" in data and str(other_farm.id) not in data
    assert '"phone": "+244923000001"' in data
    assert "750.00" in archive.read("harvest.csv").decode()


def test_export_link_tampered_or_expired_prd_01_7(api, farmer, private_root, oncommit):
    auth(api, farmer)
    with oncommit():
        eid = api.post("/api/v1/exports/").json()["id"]
    export = DataExport.objects.get(pk=eid)
    token = exports.signed_token(export)
    assert api.get(f"/api/v1/exports/download/{token}x/").status_code == 403
    DataExport.objects.filter(pk=eid).update(expires_at=timezone.now() - timedelta(minutes=1))
    r = api.get(f"/api/v1/exports/download/{token}/")
    assert r.status_code == 403 and r.json()["code"] == "export_link_expired"
    assert exports.purge_expired() == 1
    assert not DataExport.objects.get(pk=eid).file


def test_export_isolated_and_requires_auth(api, farmer, other_farmer, private_root, oncommit):
    assert api.post("/api/v1/exports/").status_code == 401
    auth(api, farmer)
    with oncommit():
        eid = api.post("/api/v1/exports/").json()["id"]
    auth(api, other_farmer)
    assert api.get(f"/api/v1/exports/{eid}/").status_code == 404
    assert api.get("/api/v1/exports/").json()["count"] == 0


def test_export_build_is_idempotent_and_failure_is_recorded(farmer, private_root, monkeypatch):
    from apps.sync.interfaces.api.entities import HANDLERS

    export = DataExport.objects.create(user=farmer)
    assert exports.build(str(export.id), HANDLERS).status == "ready"
    name = DataExport.objects.get(pk=export.id).file.name
    assert exports.build(str(export.id), HANDLERS).file.name == name
    broken = DataExport.objects.create(user=farmer)
    monkeypatch.setattr(exports, "_profile", lambda user: 1 / 0)
    assert exports.build(str(broken.id), HANDLERS).status == "failed"
