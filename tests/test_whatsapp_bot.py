import hashlib
import hmac
import io
import json
from datetime import date, timedelta

import pytest
from django.utils import timezone
from PIL import Image

from apps.climate.models import Alert, AlertRule
from apps.diagnosis.models import Diagnosis
from apps.messaging.domain import bot
from apps.messaging.domain.ports import GatewayError, MediaDownloader
from apps.messaging.infrastructure import gateways
from apps.messaging.infrastructure.gateways import FakeMediaDownloader, FakeNotificationGateway, GraphMediaDownloader
from apps.messaging.models import InboundMessage
from apps.prices.models import PricePoint

pytestmark = pytest.mark.django_db
URL = "/webhooks/whatsapp/"
SECRET = "segredo-da-app"


@pytest.fixture(autouse=True)
def whatsapp(settings, tmp_path):
    settings.WHATSAPP_APP_SECRET = SECRET
    settings.WHATSAPP_VERIFY_TOKEN = "verificar-123"
    settings.MEDIA_ROOT = tmp_path
    FakeMediaDownloader.files.clear()
    yield
    FakeMediaDownloader.files.clear()


def event(*messages) -> bytes:
    payload = {
        "object": "whatsapp_business_account",
        "entry": [{"changes": [{"value": {"messages": list(messages), "statuses": [{"id": "x"}]}}]}],
    }
    return json.dumps(payload).encode()


def text(msg_id, body, sender="244923000001"):
    return {"id": msg_id, "from": sender, "type": "text", "text": {"body": body}}


def sign(body: bytes, secret=SECRET) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def post(client, body, signature=None):
    return client.post(
        URL,
        body,
        content_type="application/json",
        HTTP_X_HUB_SIGNATURE_256=signature if signature is not None else sign(body),
    )


def replies():
    return [m["text"] for m in FakeNotificationGateway.outbox]


def test_verification_challenge(client):
    ok = client.get(URL, {"hub.mode": "subscribe", "hub.verify_token": "verificar-123", "hub.challenge": "42"})
    assert ok.status_code == 200 and ok.content == b"42"
    assert client.get(URL, {"hub.mode": "subscribe", "hub.verify_token": "x", "hub.challenge": "42"}).status_code == 403


@pytest.mark.parametrize("signature", ["", "sha256=deadbeef", None])
def test_invalid_signature_is_403_prd_17_1(client, farmer, signature):
    body = event(text("wamid.1", "AJUDA"))
    sig = sign(body, secret="outro") if signature is None else signature
    assert post(client, body, signature=sig).status_code == 403
    assert InboundMessage.objects.count() == 0


def test_without_app_secret_everything_is_refused_prd_17_1(client, settings, farmer):
    settings.WHATSAPP_APP_SECRET = ""
    body = event(text("wamid.1", "AJUDA"))
    assert post(client, body, signature=sign(body, secret="")).status_code == 403


def test_help_and_unknown_commands_prd_17_2(client, farmer, oncommit):
    with oncommit():
        r = post(client, event(text("wamid.1", "ajuda"), text("wamid.2", "bom dia"), text("wamid.3", "   ")))
    assert r.json() == {"received": 3}
    assert replies() == [bot.HELP_TEXT, bot.UNKNOWN_TEXT, bot.UNKNOWN_TEXT]
    assert FakeNotificationGateway.outbox[0]["to"] == farmer.phone


def test_price_command_uses_user_province_prd_17_2(client, farmer, huambo, maize, oncommit):
    farmer.province = huambo
    farmer.save()
    for value in (200, 250, 1300):
        PricePoint.objects.create(
            crop=maize, province=huambo, market="Praça", price_kz=value, observed_on=date.today(), source="agent"
        )
    with oncommit():
        post(client, event(text("wamid.1", "PREÇO Milho"), text("wamid.2", "preco xyz"), text("wamid.3", "PRECO feij")))
    first, second, third = replies()
    assert first == (
        "Milho · Huambo · últimos 30 dias (Kz/kg): mínimo 200,00, mediana 250,00, máximo 1 300,00 (3 registos)."
    )
    assert second.startswith("Não encontrei essa cultura")
    assert third == "Ainda não há preços de Feijão registados nos últimos 30 dias (Huambo)."


def test_alerts_command_prd_17_2(client, farmer, huambo, oncommit):
    with oncommit():
        post(client, event(text("wamid.1", "ALERTAS")))
    alert = Alert.objects.create(
        rule=AlertRule.objects.get(code="nao-pulverizar"),
        severity="warning",
        message="Evite pulverizar amanhã: chuva prevista.",
        province=huambo,
        dedup_key="k",
        valid_until=timezone.now() + timedelta(hours=5),
    )
    alert.recipients.add(farmer)
    with oncommit():
        post(client, event(text("wamid.2", "alertas")))
    assert replies() == [
        "Não há alertas ativos para as suas explorações.",
        "Alertas ativos:\n• Evite pulverizar amanhã: chuva prevista.",
    ]


def test_image_creates_diagnosis_prd_17_2(client, farmer, oncommit):
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), (30, 120, 50)).save(buf, format="JPEG")
    FakeMediaDownloader.files["media-1"] = (buf.getvalue(), "image/jpeg")
    FakeMediaDownloader.files["media-2"] = (b"nao e imagem", "image/jpeg")
    image = {"id": "wamid.9", "from": "244923000001", "type": "image", "image": {"id": "media-1"}}
    broken = {"id": "wamid.10", "from": "244923000001", "type": "image", "image": {"id": "media-2"}}
    with oncommit():
        post(client, event(image, broken))
    d = Diagnosis.objects.get()
    assert d.owner == farmer and d.source == "whatsapp" and d.status == "pending_review"
    assert replies()[0].startswith("Recebemos a fotografia") and replies()[1].startswith("Não consegui abrir")


def test_unknown_number_gets_registration_instruction_prd_17_2(client, settings, oncommit):
    settings.SITE_URL = "https://agrointel.ao"
    with oncommit():
        post(client, event(text("wamid.1", "PRECO milho", sender="244929999999")))
    assert replies() == [bot.NOT_REGISTERED_TEXT.format(site="https://agrointel.ao")]
    assert FakeNotificationGateway.outbox[0]["to"] == "+244929999999"


def test_same_message_id_is_processed_once_prd_17_3(client, farmer, oncommit):
    body = event(text("wamid.1", "AJUDA"))
    with oncommit():
        assert post(client, body).json() == {"received": 1}
    with oncommit():
        assert post(client, body).json() == {"received": 0}
    assert len(replies()) == 1 and InboundMessage.objects.count() == 1
    from apps.messaging.application import bot as service

    service.process(str(InboundMessage.objects.get().pk))  # reprocessar não volta a responder
    assert len(replies()) == 1


def test_gateway_failure_keeps_reply_and_bad_json(client, farmer, oncommit):
    FakeNotificationGateway.fail_next = 1
    with oncommit():
        post(client, event(text("wamid.1", "AJUDA")))
    assert InboundMessage.objects.get().reply == bot.HELP_TEXT
    assert post(client, b"{nao json").status_code == 400


def test_graph_media_downloader_with_simulated_transport():
    calls = []

    def transport(method, url, **kw):
        calls.append(url)
        return 200, {"url": "https://lookaside.example/f", "mime_type": "image/jpeg"}

    dl = GraphMediaDownloader(token="t", transport=transport, fetch=lambda url, headers: (200, b"bytes"))
    assert isinstance(dl, MediaDownloader)
    assert dl.download("m1") == (b"bytes", "image/jpeg") and calls == ["https://graph.facebook.com/v21.0/m1"]
    with pytest.raises(GatewayError):
        GraphMediaDownloader(token="t", transport=lambda *a, **k: (404, None)).download("m1")
    with pytest.raises(GatewayError):
        GraphMediaDownloader(token="t", transport=transport, fetch=lambda url, headers: (500, b"")).download("m1")


def test_media_downloader_factory(settings):
    assert isinstance(gateways.get_media_downloader(), FakeMediaDownloader)
    settings.WHATSAPP_TOKEN = "t"
    assert isinstance(gateways.get_media_downloader(), GraphMediaDownloader)


def test_request_bytes(monkeypatch):
    import urllib.error

    from apps.core.infrastructure import http

    class Resp(io.BytesIO):
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(http.urllib.request, "urlopen", lambda r, timeout: Resp(b"abc"))
    assert http.request_bytes("https://x.example/f") == (200, b"abc")

    def fail(r, timeout):
        raise urllib.error.HTTPError(r.full_url, 403, "x", {}, io.BytesIO(b""))

    monkeypatch.setattr(http.urllib.request, "urlopen", fail)
    assert http.request_bytes("https://x.example/f") == (403, b"")
    with pytest.raises(ValueError):
        http.request_bytes("ftp://x")


def test_parser_and_signature_rules():
    assert bot.parse("text", "Preços tomate").argument == "tomate"
    assert bot.parse("image").command == bot.BotCommand.IMAGE
    assert not bot.valid_signature(b"x", "md5=abc", "s")
    assert bot.extract_messages({"entry": [{"changes": [{"value": {"messages": [{"id": "1"}]}}]}]}) == []
