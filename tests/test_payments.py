import pytest

from apps.marketplace.application import services as market
from apps.marketplace.models import Listing, Offer
from apps.payments.application import services
from apps.payments.domain.ports import InvalidSignature, NotConfigured, PaymentProvider
from apps.payments.infrastructure.providers import FakePaymentProvider, MulticaixaExpressProvider, get_payment_provider
from apps.payments.models import PaymentEvent, PaymentIntent
from tests.conftest import auth

pytestmark = pytest.mark.django_db
PAY, HOOK = "/api/v1/payments/", "/webhooks/payments/fake/"


@pytest.fixture
def order(farmer, buyer, huambo):
    listing = Listing.objects.create(owner=farmer, kind="product", title="Milho", quantity=100, province=huambo)
    offer = Offer.objects.create(listing=listing, author=buyer, quantity=40, price_kz="250.50")
    return market.accept_offer(offer, by_user=farmer)


def webhook(client, intent, *, amount, status="paid", event_id="evt-1", tamper=False):
    body, headers = FakePaymentProvider().signed_event(
        event_id=event_id, reference=intent.provider_reference, status=status, amount_kz=amount
    )
    if tamper:
        body = body.replace(b"paid", b"pago")
    return client.post(
        HOOK,
        body,
        content_type="application/json",
        **{"HTTP_" + k.upper().replace("-", "_"): v for k, v in headers.items()},
    )


def test_flag_off_is_404_prd_08_6(api, client, buyer, order):
    auth(api, buyer)
    assert api.post(PAY, {"order": str(order.id), "idempotency_key": "k1"}, format="json").status_code == 404
    assert client.post(HOOK, b"{}", content_type="application/json").status_code == 404


def test_idempotent_payment_creation_prd_09_1(api, buyer, order, flags):
    flags("payments")
    auth(api, buyer)
    first = api.post(PAY, {"order": str(order.id), "idempotency_key": "k1"}, format="json")
    second = api.post(PAY, {"order": str(order.id), "idempotency_key": "k1"}, format="json")
    assert first.status_code == 201 and first.json()["id"] == second.json()["id"]
    assert first.json()["amount_kz"] == "10020.00" and first.json()["provider_reference"].startswith("fake-")
    assert PaymentIntent.objects.count() == 1


def test_only_buyer_pays_and_isolation(api, farmer, other_farmer, buyer, order, flags):
    flags("payments")
    auth(api, farmer)
    r = api.post(PAY, {"order": str(order.id), "idempotency_key": "k"}, format="json")
    assert r.status_code == 400  # a encomenda não é do comprador: fora do queryset
    with pytest.raises(Exception) as exc:
        services.pay_order(payer=farmer, order=order, idempotency_key="z")
    assert exc.value.code == "not_buyer"
    auth(api, buyer)
    pid = api.post(PAY, {"order": str(order.id), "idempotency_key": "k"}, format="json").json()["id"]
    auth(api, other_farmer)
    assert api.get(f"{PAY}{pid}/").status_code == 404
    api.force_authenticate(user=None)
    assert api.get(PAY).status_code == 401


def test_webhook_confirms_payment_and_is_idempotent_prd_09_2(client, buyer, order, flags):
    flags("payments")
    intent = services.pay_order(payer=buyer, order=order, idempotency_key="k")
    r = webhook(client, intent, amount="10020.00")
    assert r.status_code == 200 and r.json()["status"] == "paid"
    assert webhook(client, intent, amount="10020.00").status_code == 200
    assert PaymentEvent.objects.count() == 1
    intent.refresh_from_db()
    assert intent.status == "paid" and intent.paid_at is not None
    with pytest.raises(Exception) as exc:
        services.pay_order(payer=buyer, order=order, idempotency_key="outra")
    assert exc.value.code == "already_paid"


def test_webhook_with_invalid_signature_rejected_prd_09_2(client, buyer, order, flags):
    flags("payments")
    intent = services.pay_order(payer=buyer, order=order, idempotency_key="k")
    assert webhook(client, intent, amount="10020.00", tamper=True).status_code == 403
    assert client.post(HOOK, b"{}", content_type="application/json").status_code == 403
    intent.refresh_from_db()
    assert intent.status == "pending"


def test_amount_must_match_order_total_prd_09_3(client, buyer, order, flags):
    flags("payments")
    intent = services.pay_order(payer=buyer, order=order, idempotency_key="k")
    r = webhook(client, intent, amount="100.00")
    assert r.json()["status"] == "failed"
    intent.refresh_from_db()
    assert intent.failure_reason == "amount_mismatch"


def test_declined_and_cancelled_order(client, farmer, buyer, order, flags):
    flags("payments", "orders_full")
    intent = services.pay_order(payer=buyer, order=order, idempotency_key="k")
    assert webhook(client, intent, amount="10020.00", status="failed").json()["status"] == "failed"
    market.change_order_status(order, by_user=buyer, target="cancelled")
    with pytest.raises(Exception) as exc:
        services.pay_order(payer=buyer, order=order, idempotency_key="k2")
    assert exc.value.code == "order_cancelled"


def test_multicaixa_is_interface_only_adr_015(buyer, order, settings, client, flags):
    flags("payments")
    mcx = MulticaixaExpressProvider()
    assert isinstance(mcx, PaymentProvider)
    with pytest.raises(NotConfigured):
        mcx.start(intent_id="x", amount_kz=1, payer_phone="+244923000001")
    with pytest.raises(NotConfigured):
        mcx.parse_webhook(b"", {})
    settings.PAYMENT_PROVIDER = "multicaixa"
    with pytest.raises(Exception) as exc:
        services.pay_order(payer=buyer, order=order, idempotency_key="k")
    assert exc.value.code == "provider_not_configured"
    assert client.post("/webhooks/payments/multicaixa/", b"{}", content_type="application/json").status_code == 503
    with pytest.raises(NotConfigured):
        get_payment_provider("paypal")


def test_fake_provider_rejects_malformed_and_unsigned():
    fake = FakePaymentProvider(secret="s")
    body = b'{"id": 1}'
    with pytest.raises(InvalidSignature):
        fake.parse_webhook(body, {"X-Fake-Signature": fake.sign(body)})
    with pytest.raises(InvalidSignature):
        FakePaymentProvider(secret="").parse_webhook(body, {"X-Fake-Signature": "x"})
