import dataclasses
from datetime import date

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.accounts.models import Consent, Organization
from apps.finance.application import services
from apps.finance.domain import scorecard
from apps.finance.domain.scorecard import ScoreInputs
from apps.finance.models import AccessLog
from apps.marketplace.models import Listing, Offer, Order, Review
from apps.seasons.models import Activity, Harvest, Season
from tests.conftest import auth, make_user

pytestmark = pytest.mark.django_db


@pytest.fixture
def bank(db):
    return Organization.objects.create(name="Banco Parceiro", kind="financial")


@pytest.fixture
def key(bank):
    return services.create_key(organization=bank, name="teste", scopes=["credit_score"])[1]


@pytest.fixture
def history(farmer, buyer, plot, maize, huambo):
    season = Season.objects.create(plot=plot, crop=maize, status="harvested")
    for d in (1, 2, 3):
        Activity.objects.create(season=season, kind="weeding", date=date(2026, 12, d))
    Harvest.objects.create(season=season, date=date(2027, 3, 1), quantity_kg=4000)
    listing = Listing.objects.create(owner=farmer, kind="product", title="Milho", quantity=10, province=huambo)
    order = Order.objects.create(
        offer=Offer.objects.create(listing=listing, author=buyer, quantity=10, price_kz=1),
        seller=farmer,
        buyer=buyer,
        quantity=10,
        unit="kg",
        unit_price_kz=1,
        status="delivered",
    )
    Review.objects.create(order=order, author=buyer, target=farmer, rating=5)
    return season


def get_score(api, farmer, key):
    return api.get(f"/api/v1/partners/farmers/{farmer.id}/score/", HTTP_X_API_KEY=key)


def test_partner_needs_active_consent_prd_19_1(api, farmer, bank, key, flags):
    flags("credit_score")
    r = get_score(api, farmer, key)
    assert r.status_code == 403 and r.json()["code"] == "consent_required"
    consent = Consent.objects.create(user=farmer, scope="credit", granted_to=bank)
    assert get_score(api, farmer, key).status_code == 200
    consent.revoked_at = timezone.now()
    consent.save()
    assert get_score(api, farmer, key).status_code == 403  # verificado em cada pedido


def test_access_is_logged_and_visible_to_farmer_prd_19_4(api, farmer, bank, key, flags):
    flags("credit_score")
    get_score(api, farmer, key)
    Consent.objects.create(user=farmer, scope="credit", granted_to=bank)
    get_score(api, farmer, key)
    assert list(AccessLog.objects.order_by("created_at").values_list("allowed", flat=True)) == [False, True]
    auth(api, farmer)
    history = api.get("/api/v1/finance/accesses/").json()
    assert {h["organization"] for h in history} == {"Banco Parceiro"} and len(history) == 2


def test_key_auth_scope_and_flag(api, farmer, bank, flags):
    assert api.get(f"/api/v1/partners/farmers/{farmer.id}/score/").status_code == 404  # flag desligada
    flags("credit_score")
    assert get_score(api, farmer, "agk_00000000_falsa").status_code == 401
    assert get_score(api, farmer, "lixo").status_code == 401
    other = services.create_key(organization=bank, name="sem escopo", scopes=["credit"])[1]
    assert get_score(api, farmer, other).status_code == 403
    assert api.get(f"/api/v1/partners/farmers/{farmer.id}/score/").status_code in (401, 403)


def test_score_is_reproducible_and_explained_prd_19_2_prd_19_3(api, farmer, bank, key, history, flags):
    flags("credit_score")
    Consent.objects.create(user=farmer, scope="credit", granted_to=bank)
    first, second = get_score(api, farmer, key).json(), get_score(api, farmer, key).json()
    assert first["score"] == second["score"] and first["score_version"] == "agro-v1"
    assert first["reasons"] == second["reasons"]
    assert 0 < first["score"] <= 1000
    assert sum(r["points"] for r in first["reasons"]) >= 0.8 * first["score"]
    assert all(r["text"] for r in first["reasons"])


def test_scorecard_uses_no_personal_attributes_prd_19_2():
    fields = {f.name for f in dataclasses.fields(ScoreInputs)}
    assert fields == {
        "completed_seasons",
        "activities_per_season",
        "productivity_ratio",
        "delivered_orders",
        "average_rating",
        "reviews",
    }
    best = scorecard.compute(ScoreInputs(9, 10.0, 2.0, 20, 5.0, 3))
    assert best.score == 1000
    empty = scorecard.compute(ScoreInputs(0, 0.0, None, 0, None, 0))
    assert empty.score == 0 and empty.reasons == ()
    mid = scorecard.compute(ScoreInputs(2, 3.0, 1.0, 1, 4.0, 2))
    assert sum(r.points for r in mid.reasons) >= 0.8 * mid.score
    assert scorecard.median([3.0, 1.0, 2.0, 4.0]) == 2.5 and scorecard.median([]) is None


def test_productivity_against_provincial_median(farmer, history, huambo, maize):
    peer = make_user(phone="+244923044444")
    farm = peer.farms.create(name="Vizinha", province=huambo)
    season = Season.objects.create(plot=farm.plots.create(name="P", area_ha=2), crop=maize, status="harvested")
    Harvest.objects.create(season=season, date=date(2027, 3, 1), quantity_kg=2000)  # 1000 kg/ha
    inputs = services.score_inputs(farmer)  # 2000 kg/ha; mediana de (2000, 1000) = 1500
    assert inputs.completed_seasons == 1 and inputs.delivered_orders == 1 and inputs.reviews == 1
    assert inputs.productivity_ratio == pytest.approx(2000 / 1500, rel=1e-3)
    assert inputs.activities_per_season == 3


def test_my_score_and_create_key_command(api, farmer, bank, flags, capsys):
    flags("credit_score")
    auth(api, farmer)
    assert api.get("/api/v1/finance/my-score/").json()["score_version"] == "agro-v1"
    call_command("create_partner_key", str(bank.id), "--escopos", "credit_score", "credit")
    raw = capsys.readouterr().out.strip().splitlines()[-1]
    assert raw.startswith("agk_") and services.authenticate_key(raw).scopes == ["credit", "credit_score"]
    with pytest.raises(Exception):
        services.create_key(organization=bank, name="x", scopes=[])
