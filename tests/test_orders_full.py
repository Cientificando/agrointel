import pytest
from django.urls import reverse

from apps.marketplace.application import services
from apps.marketplace.models import Listing, Offer, Review
from tests.conftest import auth

pytestmark = pytest.mark.django_db
ORDERS = "/api/v1/marketplace/orders/"


@pytest.fixture
def order(farmer, buyer, huambo):
    listing = Listing.objects.create(owner=farmer, kind="product", title="Milho", quantity=100, province=huambo)
    offer = Offer.objects.create(listing=listing, author=buyer, quantity=100, price_kz=200)
    return services.accept_offer(offer, by_user=farmer)


def test_flag_off_hides_order_actions_prd_08_6(api, farmer, order):
    auth(api, farmer)
    for action in ("ship", "deliver", "cancel", "review"):
        assert api.post(f"{ORDERS}{order.id}/{action}/", {"rating": 5}, format="json").status_code == 404
    assert api.get(f"/api/v1/marketplace/listings/{order.offer.listing_id}/").json()["owner_reputation"] is None


def test_full_lifecycle_and_who_can_do_what_prd_07_8(api, farmer, buyer, order, flags):
    flags("orders_full")
    auth(api, buyer)
    r = api.post(f"{ORDERS}{order.id}/ship/")
    assert r.status_code == 400 and r.json()["code"] == "transition_not_allowed"  # só o vendedor envia
    auth(api, farmer)
    assert api.post(f"{ORDERS}{order.id}/ship/").json()["status"] == "in_transit"
    r = api.post(f"{ORDERS}{order.id}/cancel/")
    assert r.status_code == 400 and r.json()["code"] == "invalid_transition"
    assert api.post(f"{ORDERS}{order.id}/deliver/").json()["code"] == "transition_not_allowed"
    auth(api, buyer)
    assert api.post(f"{ORDERS}{order.id}/deliver/").json()["status"] == "delivered"
    assert api.post(f"{ORDERS}{order.id}/deliver/").json()["code"] == "invalid_transition"


def test_cancel_returns_quantity_and_reopens_listing(api, farmer, buyer, order, flags):
    flags("orders_full")
    assert order.offer.listing.status == "closed"
    auth(api, buyer)
    assert api.post(f"{ORDERS}{order.id}/cancel/").json()["status"] == "cancelled"
    listing = Listing.objects.get()
    assert listing.quantity == 100 and listing.status == "active"


def test_mutual_review_once_after_delivery_prd_07_5(api, farmer, buyer, order, flags):
    flags("orders_full")
    auth(api, buyer)
    r = api.post(f"{ORDERS}{order.id}/review/", {"rating": 5}, format="json")
    assert r.status_code == 400 and r.json()["code"] == "order_not_delivered"
    services.change_order_status(order, by_user=farmer, target="in_transit")
    services.change_order_status(order, by_user=buyer, target="delivered")
    r = api.post(f"{ORDERS}{order.id}/review/", {"rating": 4, "comment": "Bom milho"}, format="json")
    assert r.status_code == 201 and r.json()["target"] == str(farmer.id)
    r = api.post(f"{ORDERS}{order.id}/review/", {"rating": 5}, format="json")
    assert r.status_code == 400 and r.json()["code"] == "already_reviewed"
    assert api.post(f"{ORDERS}{order.id}/review/", {"rating": 9}, format="json").status_code == 400
    auth(api, farmer)
    assert api.post(f"{ORDERS}{order.id}/review/", {"rating": 5}, format="json").status_code == 201
    assert Review.objects.count() == 2


def test_reputation_visible_on_listing_prd_07_7(api, farmer, buyer, order, flags, huambo):
    flags("orders_full")
    services.change_order_status(order, by_user=farmer, target="in_transit")
    services.change_order_status(order, by_user=buyer, target="delivered")
    services.review_order(order, author=buyer, rating=4)
    other = Listing.objects.create(owner=farmer, kind="product", title="Feijão", quantity=5, province=huambo)
    body = api.get(f"/api/v1/marketplace/listings/{other.id}/").json()
    assert body["owner_reputation"] == {"average": 4.0, "reviews": 1, "delivered_orders": 1}


def test_non_party_cannot_act(api, other_farmer, order, flags):
    flags("orders_full")
    auth(api, other_farmer)
    assert api.post(f"{ORDERS}{order.id}/ship/").status_code == 404
    with pytest.raises(Exception) as exc:
        services.review_order(order, author=other_farmer, rating=3)
    assert exc.value.code == "not_party"


def test_order_actions_via_web(client, farmer, buyer, order, flags, oncommit):
    url = lambda action: reverse("web:order-action", args=[order.pk, action])  # noqa: E731
    client.force_login(farmer)
    assert client.post(url("transporte")).status_code == 404  # flag desligada
    flags("orders_full")
    assert "Enviar" in client.get(reverse("web:orders")).content.decode()
    client.post(url("transporte"))
    client.force_login(buyer)
    with oncommit():
        client.post(url("entregue"))
    client.post(url("avaliar"), {"rating": "5"})
    r = client.post(url("avaliar"), {"rating": "5"}, follow=True)
    assert "Já avaliou esta encomenda." in r.content.decode()
    assert client.post(url("outra")).status_code == 404
    client.force_login(farmer)
    other = Listing.objects.create(
        owner=farmer, kind="product", title="Lote", quantity=1, province=order.offer.listing.province
    )
    client.force_login(buyer)
    body = client.get(reverse("web:listing-detail", args=[other.pk])).content.decode()
    assert "★ 5,0 (1 avaliações) · 1 encomendas entregues" in body
