import pytest

from apps.accounts.models import Organization
from apps.finance.application import services
from apps.finance.models import AccessLog, LoanApplication
from tests.conftest import auth, make_user

pytestmark = pytest.mark.django_db
LOANS, PARTNER = "/api/v1/finance/loans/", "/api/v1/partners/loans/"


@pytest.fixture
def bank(db):
    return Organization.objects.create(name="Banco Parceiro", kind="financial")


@pytest.fixture
def key(bank):
    return services.create_key(organization=bank, name="crédito", scopes=["credit"])[1]


@pytest.fixture
def application(api, farmer, bank, flags):
    flags("credit")
    auth(api, farmer)
    r = api.post(LOANS, {"partner": bank.id, "amount_kz": "250000.00", "purpose": "Compra de sementes"}, format="json")
    assert r.status_code == 201, r.content
    api.force_authenticate(user=None)
    return LoanApplication.objects.get(pk=r.json()["id"])


def test_flag_off_is_404_prd_08_6(api, farmer, key):
    auth(api, farmer)
    assert api.get(LOANS).status_code == 404
    api.force_authenticate(user=None)
    assert api.get(PARTNER, HTTP_X_API_KEY=key).status_code == 404


def test_validation_and_isolation(api, farmer, other_farmer, flags, application):
    coop = Organization.objects.create(name="Coop", kind="cooperative")
    auth(api, farmer)
    r = api.post(LOANS, {"partner": coop.id, "amount_kz": "100", "purpose": "x"}, format="json")
    assert r.status_code == 400 and r.json()["code"] == "not_financial"
    assert (
        api.post(LOANS, {"partner": application.partner_id, "amount_kz": "0", "purpose": "x"}, format="json").json()[
            "code"
        ]
        == "invalid_amount"
    )
    auth(api, other_farmer)
    assert api.get(f"{LOANS}{application.id}/").status_code == 404
    api.force_authenticate(user=None)
    assert api.get(LOANS).status_code == 401


def test_partner_decides_with_reason_prd_19_5(api, key, application):
    listing = api.get(PARTNER, HTTP_X_API_KEY=key).json()
    assert listing["results"][0]["purpose"] == "Compra de sementes"
    r = api.post(
        f"{PARTNER}{application.id}/decide/", {"decision": "approved", "reason": " "}, format="json", HTTP_X_API_KEY=key
    )
    assert r.status_code == 400
    r = api.post(
        f"{PARTNER}{application.id}/decide/",
        {"decision": "approved", "reason": "Histórico regular"},
        format="json",
        HTTP_X_API_KEY=key,
    )
    assert r.status_code == 200 and r.json()["status"] == "approved"
    assert AccessLog.objects.filter(resource="loan_decision", allowed=True).count() == 1
    r = api.post(
        f"{PARTNER}{application.id}/decide/", {"decision": "declined", "reason": "x"}, format="json", HTTP_X_API_KEY=key
    )
    assert r.json()["code"] == "loan_not_pending"


def test_agrointel_never_grants_credit_prd_19_5(api, farmer, application, flags):
    """Nem o produtor, nem a equipa, nem outra instituição podem decidir."""
    staff = make_user(phone="+244923011111", is_staff=True, is_superuser=True)
    for user in (farmer, staff):
        auth(api, user)
        r = api.post(f"{PARTNER}{application.id}/decide/", {"decision": "approved", "reason": "x"}, format="json")
        assert r.status_code in (401, 403)
    api.force_authenticate(user=None)
    other_bank = Organization.objects.create(name="Outro Banco", kind="financial")
    other_key = services.create_key(organization=other_bank, name="k", scopes=["credit"])[1]
    r = api.post(
        f"{PARTNER}{application.id}/decide/",
        {"decision": "approved", "reason": "x"},
        format="json",
        HTTP_X_API_KEY=other_key,
    )
    assert r.status_code == 404
    score_only = services.create_key(organization=application.partner, name="s", scopes=["credit_score"])[1]
    assert api.get(PARTNER, HTTP_X_API_KEY=score_only).status_code == 403
    assert LoanApplication.objects.get().status == "submitted"


def test_farmer_can_withdraw_before_decision(api, farmer, key, application):
    auth(api, farmer)
    assert api.post(f"{LOANS}{application.id}/withdraw/").json()["status"] == "withdrawn"
    assert api.post(f"{LOANS}{application.id}/withdraw/").json()["code"] == "loan_not_pending"
