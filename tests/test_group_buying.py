import pytest

from apps.accounts.models import Membership, Organization
from apps.marketplace.models import InputRequest, Listing
from tests.conftest import auth, make_user

pytestmark = pytest.mark.django_db
URL = "/api/v1/marketplace/input-requests/"


@pytest.fixture
def coop(farmer, other_farmer):
    org = Organization.objects.create(name="Coop Esperança", kind="cooperative")
    admin = make_user(phone="+244923033333", account_type="cooperative", full_name="Coop Admin")
    Membership.objects.create(user=admin, organization=org, role="admin")
    Membership.objects.create(user=farmer, organization=org)
    Membership.objects.create(user=other_farmer, organization=org)
    org.admin = admin
    return org


def ask(api, user, coop, description="Adubo NPK 12-24-12", quantity="100"):
    auth(api, user)
    return api.post(
        URL, {"cooperative": coop.id, "description": description, "quantity": quantity, "unit": "kg"}, format="json"
    )


def test_aggregate_member_requests_into_one_demand_listing_prd_21_3(api, farmer, other_farmer, coop, huambo, flags):
    flags("group_buying")
    assert ask(api, farmer, coop).status_code == 201
    assert ask(api, other_farmer, coop, description="adubo npk 12-24-12", quantity="250").status_code == 201
    ask(api, farmer, coop, description="Sementes de milho", quantity="20")
    auth(api, coop.admin)
    r = api.post(
        f"{URL}aggregate/",
        {"cooperative": coop.id, "description": "Adubo NPK 12-24-12", "unit": "kg", "province": huambo.id},
        format="json",
    )
    assert r.status_code == 201, r.content
    listing = Listing.objects.get(pk=r.json()["id"])
    assert listing.kind == "demand" and listing.quantity == 350 and listing.owner == coop.admin
    assert "2 membros" in listing.title
    assert InputRequest.objects.filter(listing=listing, status="aggregated").count() == 2
    assert InputRequest.objects.filter(status="open").count() == 1
    r = api.post(
        f"{URL}aggregate/",
        {"cooperative": coop.id, "description": "Adubo NPK 12-24-12", "unit": "kg", "province": huambo.id},
        format="json",
    )
    assert r.json()["code"] == "nothing_to_aggregate"


def test_only_members_request_and_only_admin_aggregates(api, farmer, buyer, coop, huambo, flags):
    flags("group_buying")
    r = ask(api, buyer, coop)
    assert r.status_code == 400 and r.json()["code"] == "not_member"
    ask(api, farmer, coop)
    auth(api, farmer)
    r = api.post(
        f"{URL}aggregate/",
        {"cooperative": coop.id, "description": "Adubo NPK 12-24-12", "unit": "kg", "province": huambo.id},
        format="json",
    )
    assert r.json()["code"] == "not_admin"
    other_org = Organization.objects.create(name="Empresa", kind="buyer")
    assert ask(api, farmer, other_org).json()["code"] == "not_cooperative"
    assert ask(api, farmer, coop, quantity="0").json()["code"] == "non_positive"


def test_isolation_auth_and_flag(api, farmer, other_farmer, coop, flags):
    assert ask(api, farmer, coop).status_code == 404  # flag desligada
    flags("group_buying")
    rid = ask(api, farmer, coop).json()["id"]
    auth(api, other_farmer)
    assert api.get(f"{URL}{rid}/").status_code == 404
    api.force_authenticate(user=None)
    assert api.get(URL).status_code == 401
