import pytest

from apps.accounts.models import Consent, Organization
from tests.conftest import auth

pytestmark = pytest.mark.django_db

REGISTER = "/api/v1/accounts/register/"


def payload(**over):
    data = {"phone": "923111222", "full_name": "Maria Kiala", "account_type": "farmer", "password": "Campo-Verde-2026"}
    data.update(over)
    return data


def test_register_normalizes_phone_prd_01_1(api):
    r = api.post(REGISTER, payload(), format="json")
    assert r.status_code == 201, r.content
    assert r.json()["phone"] == "+244923111222"


def test_register_duplicate_phone_rejected_prd_01_1(api):
    api.post(REGISTER, payload(), format="json")
    r = api.post(REGISTER, payload(phone="+244923111222"), format="json")
    assert r.status_code == 400
    assert r.json()["code"] == "phone_taken"


def test_register_restricted_type_rejected_prd_01_2(api):
    r = api.post(REGISTER, payload(account_type="agronomist"), format="json")
    assert r.status_code == 400
    assert r.json()["code"] == "account_type_restricted"


def test_jwt_flow_prd_01_3(api):
    api.post(REGISTER, payload(), format="json")
    r = api.post("/api/v1/auth/token/", {"phone": "+244923111222", "password": "Campo-Verde-2026"}, format="json")
    assert r.status_code == 200
    token = r.json()["access"]
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    me = api.get("/api/v1/accounts/me/")
    assert me.status_code == 200 and me.json()["full_name"] == "Maria Kiala"


def test_me_requires_auth(api):
    assert api.get("/api/v1/accounts/me/").status_code == 401


def test_consent_revoke_prd_01_6(api, farmer):
    org = Organization.objects.create(name="Banco Parceiro", kind="financial")
    auth(api, farmer)
    r = api.post("/api/v1/accounts/consents/", {"scope": "credit", "granted_to": str(org.id)}, format="json")
    assert r.status_code == 201
    cid = r.json()["id"]
    r = api.post(f"/api/v1/accounts/consents/{cid}/revoke/")
    assert r.status_code == 200 and r.json()["is_active"] is False
    assert Consent.objects.get(pk=cid).revoked_at is not None


def test_consents_isolated_by_user(api, farmer, other_farmer):
    Consent.objects.create(user=other_farmer, scope="credit")
    auth(api, farmer)
    assert api.get("/api/v1/accounts/consents/").json()["count"] == 0
