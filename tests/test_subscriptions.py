from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.views import APIView

from apps.payments.application import services as payments
from apps.payments.infrastructure.providers import FakePaymentProvider
from apps.subscriptions.application import services
from apps.subscriptions.interfaces.api.permissions import entitlement_required
from apps.subscriptions.models import Plan, Subscription
from tests.conftest import auth

pytestmark = pytest.mark.django_db
URL = "/api/v1/subscriptions/"


class CoopReport(APIView):
    permission_classes = [entitlement_required("cooperative_dashboard")]

    def get(self, request):
        return Response({"ok": True})


def confirm(intent):
    body, headers = FakePaymentProvider().signed_event(
        event_id=f"evt-{intent.pk}", reference=intent.provider_reference, status="paid", amount_kz=str(intent.amount_kz)
    )
    payments.handle_webhook(provider=FakePaymentProvider(), body=body, headers=headers)


def test_plans_seeded_without_invented_prices():
    plans = {p.code: p for p in Plan.objects.prefetch_related("entitlements")}
    assert set(plans) == {"pro", "business"}
    assert all(p.price_kz == 0 and "por definir" in p.notes for p in plans.values())


def test_flag_off_404_and_plans_listing(api, farmer, flags):
    auth(api, farmer)
    assert api.get(URL).status_code == 404
    flags("subscriptions")
    plans = api.get(f"{URL}plans/").json()
    assert {p["code"]: p["features"] for p in plans}["pro"] == ["cooperative_dashboard"]


def test_plan_without_price_cannot_be_subscribed_prd_11_1(api, farmer, flags):
    flags("subscriptions")
    auth(api, farmer)
    r = api.post(URL, {"plan": "pro", "idempotency_key": "k"}, format="json")
    assert r.status_code == 400 and r.json()["code"] == "plan_price_undefined"


def test_paid_subscription_activates_and_unlocks_feature_prd_11_1_prd_11_2(api, farmer, flags, oncommit):
    flags("subscriptions")
    Plan.objects.filter(code="pro").update(price_kz=5000)
    view = CoopReport.as_view()
    request = APIRequestFactory().get("/")
    force_authenticate(request, user=farmer)
    assert view(request).status_code == 402
    auth(api, farmer)
    r = api.post(URL, {"plan": "pro", "idempotency_key": "k"}, format="json")
    assert r.status_code == 201 and r.json()["status"] == "pending" and r.json()["payment"]["amount_kz"] == "5000.00"
    assert api.post(URL, {"plan": "pro", "idempotency_key": "k"}, format="json").json()["id"] == r.json()["id"]
    sub = Subscription.objects.get()
    with oncommit():
        confirm(sub.payment)
    sub.refresh_from_db()
    assert sub.status == "active" and (sub.ends_at - sub.starts_at) == timedelta(days=30)
    request = APIRequestFactory().get("/")
    force_authenticate(request, user=farmer)
    assert view(request).status_code == 200
    r = api.post(URL, {"plan": "pro", "idempotency_key": "k2"}, format="json")
    assert r.json()["code"] == "already_subscribed"


def test_expired_subscription_loses_entitlement_prd_11_2(farmer):
    plan = Plan.objects.get(code="business")
    Subscription.objects.create(
        user=farmer,
        plan=plan,
        status="active",
        starts_at=timezone.now() - timedelta(days=40),
        ends_at=timezone.now() - timedelta(days=10),
    )
    assert services.has_entitlement(farmer, "buyer_dashboard") is False


def test_inactive_plan_and_isolation(api, farmer, other_farmer, flags):
    flags("subscriptions")
    Plan.objects.filter(code="pro").update(price_kz=100, is_active=False)
    with pytest.raises(Exception) as exc:
        services.subscribe(user=farmer, plan=Plan.objects.get(code="pro"), idempotency_key="x")
    assert exc.value.code == "plan_inactive"
    Plan.objects.filter(code="business").update(price_kz=100)
    sub = services.subscribe(user=farmer, plan=Plan.objects.get(code="business"), idempotency_key="y")
    auth(api, other_farmer)
    assert api.get(f"{URL}{sub.id}/").status_code == 404
