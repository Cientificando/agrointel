import io
import json
import urllib.error

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from apps.core.infrastructure import http
from apps.diagnosis.models import Diagnosis
from apps.marketplace.models import Listing
from apps.messaging.application import services
from apps.messaging.domain.ports import GatewayError, NotificationGateway, SmsGateway
from apps.messaging.domain.rules import retry_delay
from apps.messaging.domain.templates import render
from apps.messaging.infrastructure import gateways
from apps.messaging.infrastructure.gateways import (
    FakeNotificationGateway,
    FakeSmsGateway,
    HttpSmsGateway,
    WhatsAppCloudGateway,
)
from apps.messaging.models import Notification, NotificationPreference
from tests.conftest import auth

pytestmark = pytest.mark.django_db
URL = "/api/v1/notifications/"


def image_file():
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), (10, 120, 60)).save(buf, format="JPEG")
    return SimpleUploadedFile("f.jpg", buf.getvalue(), content_type="image/jpeg")


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


def test_diagnosis_review_notifies_farmer_prd_14_1_prd_04_5(api, farmer, agronomist, oncommit):
    d = Diagnosis.objects.create(owner=farmer, image=image_file())
    auth(api, agronomist)
    with oncommit():
        r = api.post(f"/api/v1/diagnosis/{d.id}/review/", {"pest": "tuta-absoluta"}, format="json")
    assert r.status_code == 200
    notes = Notification.objects.filter(recipient=farmer)
    assert {n.channel for n in notes} == {"in_app", "whatsapp"}
    assert all("Traça-do-tomateiro" in n.body for n in notes)
    assert notes.get(channel="whatsapp").status == "sent"
    assert FakeNotificationGateway.outbox[0]["to"] == farmer.phone


def test_offer_accepted_notifies_author_prd_14_1(api, farmer, buyer, huambo, oncommit):
    listing = Listing.objects.create(owner=farmer, kind="product", title="Feijão", quantity=100, province=huambo)
    auth(api, buyer)
    oid = api.post(
        "/api/v1/marketplace/offers/", {"listing": str(listing.id), "quantity": "50", "price_kz": "500"}, format="json"
    ).json()["id"]
    auth(api, farmer)
    with oncommit():
        assert api.post(f"/api/v1/marketplace/offers/{oid}/accept/").status_code == 201
    n = Notification.objects.get(recipient=buyer, channel="in_app")
    assert n.template == "offer_accepted" and "Feijão" in n.body


def test_gateway_failure_retries_and_keeps_notification_prd_14_2(farmer, oncommit):
    FakeNotificationGateway.fail_next = 1
    with oncommit():
        services.notify(recipient=farmer, template="generic", context={"message": "Olá"})
    n = Notification.objects.get(recipient=farmer, channel="whatsapp")
    assert n.status == "sent" and n.attempts == 2


def test_gateway_down_marks_failed_after_5_attempts_prd_14_2(farmer, oncommit):
    FakeNotificationGateway.fail_next = 99
    with oncommit():
        services.notify(recipient=farmer, template="generic", context={"message": "Olá"})
    n = Notification.objects.get(recipient=farmer, channel="whatsapp")
    assert n.status == "failed" and n.attempts == 5 and n.last_error
    assert services.deliver(str(n.id)).attempts == 5  # não excede o máximo


def test_deliver_is_idempotent_prd_14_2(farmer, oncommit):
    with oncommit():
        services.notify(recipient=farmer, template="generic", context={"message": "Olá"})
    n = Notification.objects.get(recipient=farmer, channel="whatsapp")
    services.deliver(str(n.id))
    assert len(FakeNotificationGateway.outbox) == 1


def test_unexpected_error_is_sanitized(farmer, monkeypatch):
    class Boom:
        def send(self, *, to, text):
            raise RuntimeError("token=segredo")

    monkeypatch.setattr(services, "get_whatsapp_gateway", lambda: Boom())
    n = Notification.objects.create(recipient=farmer, channel="whatsapp", template="generic", body="x")
    services.deliver(str(n.id))
    n.refresh_from_db()
    assert n.status == "failed" and "segredo" not in n.last_error


def test_sms_channel_and_preferences(api, farmer, oncommit):
    NotificationPreference.objects.create(user=farmer, whatsapp_enabled=False, sms_enabled=True)
    with oncommit():
        services.notify(recipient=farmer, template="generic", context={"message": "Teste"})
    assert {n.channel for n in Notification.objects.filter(recipient=farmer)} == {"in_app", "sms"}
    assert FakeSmsGateway.outbox[0]["text"] == "Teste"


def test_inbox_list_read_and_isolation_prd_14_3(api, farmer, other_farmer):
    mine = services.notify(recipient=farmer, template="generic", context={"message": "A"}, external=False)[0]
    theirs = services.notify(recipient=other_farmer, template="generic", context={"message": "B"}, external=False)[0]
    assert api.get(URL).status_code == 401
    auth(api, farmer)
    body = api.get(URL).json()
    assert [x["body"] for x in body["results"]] == ["A"]
    assert api.get(f"{URL}{theirs.id}/").status_code == 404
    assert api.post(f"{URL}{theirs.id}/read/").status_code == 404
    r = api.post(f"{URL}{mine.id}/read/")
    assert r.status_code == 200 and r.json()["is_read"] is True
    assert api.get(f"{URL}?unread=true").json()["count"] == 0


def test_read_all_prd_14_3(api, farmer):
    for i in range(3):
        services.notify(recipient=farmer, template="generic", context={"message": str(i)}, external=False)
    auth(api, farmer)
    assert api.post(f"{URL}read-all/").json() == {"updated": 3}


def test_preferences_api(api, farmer):
    auth(api, farmer)
    assert api.get(f"{URL}preferences/").json() == {"whatsapp_enabled": True, "sms_enabled": False}
    r = api.patch(f"{URL}preferences/", {"sms_enabled": True}, format="json")
    assert r.status_code == 200 and r.json()["sms_enabled"] is True


def test_whatsapp_adapter_with_simulated_transport():
    calls = []

    def transport(method, url, **kw):
        calls.append((method, url, kw))
        return 200, {"messages": [{"id": "wamid.1"}]}

    gw = WhatsAppCloudGateway(token="tok", phone_id="123", transport=transport)
    assert isinstance(gw, NotificationGateway)
    assert gw.send(to="+244923000001", text="Olá") == "wamid.1"
    method, url, kw = calls[0]
    assert url == "https://graph.facebook.com/v21.0/123/messages"
    assert kw["payload"]["to"] == "244923000001" and kw["payload"]["text"]["body"] == "Olá"
    assert kw["headers"]["Authorization"] == "Bearer tok"


@pytest.mark.parametrize("response", [(401, {"error": {"message": "token tok inválido"}}), (200, {"x": 1})])
def test_whatsapp_adapter_errors_are_sanitized(response):
    gw = WhatsAppCloudGateway(token="tok", phone_id="1", transport=lambda *a, **k: response)
    with pytest.raises(GatewayError) as exc:
        gw.send(to="+244923000001", text="x")
    assert "tok" not in str(exc.value)


def test_http_sms_adapter():
    gw = HttpSmsGateway(url="https://sms.example/send", token="t", transport=lambda *a, **k: (201, {"id": "s1"}))
    assert isinstance(gw, SmsGateway) and gw.send_sms(to="+244923000001", text="x") == "s1"
    down = HttpSmsGateway(url="https://sms.example/send", token="t", transport=lambda *a, **k: (500, None))
    with pytest.raises(GatewayError):
        down.send_sms(to="+244923000001", text="x")


def test_gateway_factories(settings):
    assert isinstance(gateways.get_whatsapp_gateway(), FakeNotificationGateway)
    assert isinstance(gateways.get_sms_gateway(), FakeSmsGateway)
    settings.WHATSAPP_TOKEN, settings.WHATSAPP_PHONE_ID = "t", "p"
    settings.SMS_HTTP_URL, settings.SMS_HTTP_TOKEN = "https://sms.example", "t"
    assert isinstance(gateways.get_whatsapp_gateway(), WhatsAppCloudGateway)
    assert isinstance(gateways.get_sms_gateway(), HttpSmsGateway)
    settings.WHATSAPP_TOKEN = ""
    settings.NOTIFICATION_GATEWAY = "apps.messaging.infrastructure.gateways.ConsoleNotificationGateway"
    assert gateways.get_whatsapp_gateway().send(to="1", text="x").startswith("console-")
    settings.NOTIFICATION_GATEWAY = "apps.messaging.domain.templates.render"
    with pytest.raises(TypeError):
        gateways.get_whatsapp_gateway()


def test_templates_and_backoff():
    assert render("otp", {"code": "123456"}).startswith("AgroIntel: o seu código é 123456")
    assert render("offer_accepted", {}) == ""
    assert [retry_delay(a) for a in (1, 2, 3, 4)] == [60, 120, 240, 480]


class _Resp(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_http_transport(monkeypatch):
    seen = {}

    def fake_urlopen(request, timeout):
        seen["url"], seen["data"] = request.full_url, request.data
        return _Resp(json.dumps({"ok": True}).encode())

    monkeypatch.setattr(http.urllib.request, "urlopen", fake_urlopen)
    assert http.request_json("POST", "https://x.example/a", payload={"a": 1}, params={"q": 1}) == (200, {"ok": True})
    assert seen["url"] == "https://x.example/a?q=1" and json.loads(seen["data"]) == {"a": 1}
    http.request_json("POST", "https://x.example/a?z=1", payload={"a": 1}, form=True, params={"q": 2})
    assert seen["data"] == b"a=1" and seen["url"].endswith("?z=1&q=2")

    def failing(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 503, "x", {}, io.BytesIO(b"not json"))

    monkeypatch.setattr(http.urllib.request, "urlopen", failing)
    assert http.request_json("GET", "https://x.example") == (503, None)
    monkeypatch.setattr(http.urllib.request, "urlopen", lambda r, timeout: _Resp(b""))
    assert http.request_json("GET", "https://x.example") == (200, None)
    with pytest.raises(ValueError):
        http.request_json("GET", "file:///etc/passwd")
