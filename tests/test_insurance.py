from datetime import date
from decimal import Decimal

import pytest

from apps.accounts.models import Organization
from apps.climate.domain.ports import RainfallHistory
from apps.climate.infrastructure.weather import (
    FakeWeatherProvider,
    OpenMeteoArchive,
    WeatherUnavailable,
    get_rainfall_history,
)
from apps.farms.models import Farm
from apps.finance.application import insurance, services
from apps.finance.domain import insurance as rules
from apps.finance.models import InsuranceClaim, InsurancePolicy
from apps.finance.tasks import check_insurance_policies
from tests.conftest import auth

pytestmark = pytest.mark.django_db
PRODUCT = {
    "name": "Seca — milho",
    "window_days": 30,
    "expected_rain_mm": "120.00",
    "deficit_trigger_pct": "40.00",
    "payout_pct": "50.00",
    "premium_rate_pct": "5.00",
}


@pytest.fixture
def insurer(db):
    return Organization.objects.create(name="Seguradora Parceira", kind="financial")


@pytest.fixture
def key(insurer):
    return services.create_key(organization=insurer, name="seguros", scopes=["insurance"])[1]


@pytest.fixture
def product(api, key, flags):
    flags("insurance")
    r = api.post("/api/v1/partners/insurance/products/", PRODUCT, format="json", HTTP_X_API_KEY=key)
    assert r.status_code == 201, r.content
    from apps.finance.models import InsuranceProduct

    return InsuranceProduct.objects.get(pk=r.json()["id"])


@pytest.fixture
def located_farm(farmer, huambo):
    return Farm.objects.create(
        owner=farmer, name="Lavra", province=huambo, latitude=Decimal("-12.776"), longitude=Decimal("15.739")
    )


def buy(api, farmer, product, farm):
    auth(api, farmer)
    r = api.post(
        "/api/v1/insurance/policies/",
        {
            "product": str(product.id),
            "farm": str(farm.id),
            "insured_amount_kz": "200000.00",
            "start_date": "2027-01-01",
        },
        format="json",
    )
    assert r.status_code == 201, r.content
    return InsurancePolicy.objects.get(pk=r.json()["id"])


def test_quote_and_policy(api, farmer, product, located_farm):
    auth(api, farmer)
    q = api.post(
        "/api/v1/insurance/products/quote/", {"product": str(product.id), "insured_amount_kz": "200000"}, format="json"
    ).json()
    assert q == {"premium_kz": "10000.00", "trigger_threshold_mm": "72.00"}
    policy = buy(api, farmer, product, located_farm)
    assert policy.premium_kz == Decimal("10000.00") and policy.end_date == date(2027, 1, 30)


def test_rain_deficit_triggers_claim_prd_20_1(api, farmer, product, located_farm, key):
    policy = buy(api, farmer, product, located_farm)
    FakeWeatherProvider.daily_rain_mm = 1.0  # 30 mm na janela < limiar de 72 mm
    assert insurance.check_policies(today=date(2027, 2, 1)) == 1
    policy.refresh_from_db()
    claim = InsuranceClaim.objects.get()
    assert policy.status == "triggered" and claim.status == "pending"
    assert claim.data["observed_mm"] == "30.00" and claim.data["deficit_pct"] == "75.00"
    assert claim.payout_kz == Decimal("100000.00")
    assert insurance.check_policies(today=date(2027, 2, 2)) == 0  # idempotente
    api.force_authenticate(user=None)
    r = api.post(
        f"/api/v1/partners/insurance/claims/{claim.id}/decide/",
        {"decision": "approved", "reason": "Seca"},
        format="json",
        HTTP_X_API_KEY=key,
    )
    assert r.status_code == 200 and r.json()["status"] == "approved"


def test_normal_rain_no_claim_prd_20_1(api, farmer, product, located_farm):
    policy = buy(api, farmer, product, located_farm)
    FakeWeatherProvider.daily_rain_mm = 4.0  # 120 mm na janela
    assert insurance.check_policies(today=date(2027, 2, 1)) == 0
    policy.refresh_from_db()
    assert policy.status == "expired" and not InsuranceClaim.objects.exists()


def test_policy_not_checked_before_window_ends(api, farmer, product, located_farm):
    buy(api, farmer, product, located_farm)
    FakeWeatherProvider.daily_rain_mm = 0.0
    assert insurance.check_policies(today=date(2027, 1, 30)) == 0
    assert InsurancePolicy.objects.get().status == "active"
    assert check_insurance_policies.delay().get() == 0


def test_validation_isolation_and_flag(api, farmer, other_farmer, product, located_farm, key, huambo, flags):
    auth(api, farmer)
    bare = Farm.objects.create(owner=farmer, name="Sem GPS", province=huambo)
    r = api.post(
        "/api/v1/insurance/policies/",
        {"product": str(product.id), "farm": str(bare.id), "insured_amount_kz": "100", "start_date": "2027-01-01"},
        format="json",
    )
    assert r.status_code == 400 and r.json()["code"] == "farm_without_location"
    auth(api, other_farmer)
    r = api.post(
        "/api/v1/insurance/policies/",
        {
            "product": str(product.id),
            "farm": str(located_farm.id),
            "insured_amount_kz": "100",
            "start_date": "2027-01-01",
        },
        format="json",
    )
    assert r.json()["code"] == "not_owner"
    policy = buy(api, farmer, product, located_farm)
    auth(api, other_farmer)
    assert api.get(f"/api/v1/insurance/policies/{policy.id}/").status_code == 404
    api.force_authenticate(user=None)
    assert api.get("/api/v1/insurance/policies/").status_code == 401
    bad = {**PRODUCT, "payout_pct": "150"}
    assert api.post("/api/v1/partners/insurance/products/", bad, format="json", HTTP_X_API_KEY=key).status_code == 400
    other = services.create_key(organization=product.partner, name="x", scopes=["credit"])[1]
    assert api.get("/api/v1/partners/insurance/claims/", HTTP_X_API_KEY=other).status_code == 403


def test_flag_off_is_404(api, farmer, key):
    auth(api, farmer)
    assert api.get("/api/v1/insurance/products/").status_code == 404


def test_rules_and_archive_adapter():
    t = rules.ProductTerms(30, Decimal("100"), Decimal("30"), Decimal("40"), Decimal("2"))
    assert rules.evaluate(t, Decimal("69"), Decimal("1000"))["payout_kz"] == "400.00"
    assert rules.evaluate(t, Decimal("70"), Decimal("1000")) is None
    with pytest.raises(Exception):
        rules.validate_terms(rules.ProductTerms(0, Decimal("1"), Decimal("1"), Decimal("1"), Decimal("1")))
    with pytest.raises(Exception):
        rules.premium(t, Decimal("0"))
    calls = []

    def transport(method, url, **kw):
        calls.append((url, kw["params"]))
        return 200, {"daily": {"time": ["2027-01-01", "2027-01-02"], "precipitation_sum": [2.5, None]}}

    archive = OpenMeteoArchive(transport=transport)
    assert isinstance(archive, RainfallHistory)
    assert archive.rainfall(-12.8, 15.7, date(2027, 1, 1), date(2027, 1, 2)) == [
        (date(2027, 1, 1), 2.5),
        (date(2027, 1, 2), 0.0),
    ]
    assert calls[0][0] == "https://archive-api.open-meteo.com/v1/archive"
    assert calls[0][1]["daily"] == "precipitation_sum"
    for response in [(500, None), (200, {"daily": {}})]:
        with pytest.raises(WeatherUnavailable):
            OpenMeteoArchive(transport=lambda *a, r=response, **k: r).rainfall(0, 0, date(2027, 1, 1), date(2027, 1, 1))
    assert isinstance(get_rainfall_history(), FakeWeatherProvider)


def test_unavailable_history_skips_policy(api, farmer, product, located_farm):
    buy(api, farmer, product, located_farm)

    class Down:
        def rainfall(self, *a):
            raise WeatherUnavailable("x")

    assert insurance.check_policies(today=date(2027, 3, 1), history=Down()) == 0
    assert InsurancePolicy.objects.get().status == "active"
