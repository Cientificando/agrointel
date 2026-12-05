import io
import re
from datetime import date
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from apps.accounts.models import Consent, Organization, User
from apps.advisory.application.services import ingest_document
from apps.advisory.models import Conversation
from apps.diagnosis.models import Diagnosis
from apps.farms.models import Farm, Plot
from apps.marketplace.models import Listing, Offer, Order
from apps.messaging.application.services import notify
from apps.messaging.infrastructure.gateways import FakeSmsGateway
from apps.messaging.models import Notification
from apps.prices.models import PricePoint
from apps.seasons.models import Activity, Harvest, Season
from apps.sync.models import DataExport
from tests.conftest import make_user

pytestmark = pytest.mark.django_db

FARMER, BUYER, SUPPLIER, AGRO, AGENT = "farmer", "buyer", "supplier", "agronomist", "agent"
ALL = {FARMER, BUYER, SUPPLIER, AGRO, AGENT}


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.PRIVATE_STORAGE_ROOT = str(tmp_path / "private")


@pytest.fixture
def users(farmer, buyer, supplier, agronomist, agent):
    return {FARMER: farmer, BUYER: buyer, SUPPLIER: supplier, AGRO: agronomist, AGENT: agent}


@pytest.fixture
def world(farmer, plot, maize, huambo):
    season = Season.objects.create(plot=plot, crop=maize, status="active")
    listing = Listing.objects.create(owner=farmer, kind="product", title="Milho seco", quantity=100, province=huambo)
    conversation = Conversation.objects.create(user=farmer, title="Pergunta")
    return {"season": season, "listing": listing, "conversation": conversation}


def screens(world, plot):
    return [
        (reverse("web:dashboard"), ALL),
        (reverse("web:account"), ALL),
        (reverse("web:otp"), ALL),
        (reverse("web:farm-list"), {FARMER}),
        (reverse("web:farm-detail", args=[plot.farm_id]), {FARMER}),
        (reverse("web:season-detail", args=[world["season"].pk]), {FARMER}),
        (reverse("web:diagnosis"), {FARMER}),
        (reverse("web:review-queue"), {AGRO}),
        (reverse("web:market"), {FARMER, BUYER, SUPPLIER}),
        (reverse("web:listing-detail", args=[world["listing"].pk]), {FARMER, BUYER, SUPPLIER}),
        (reverse("web:my-listings"), {FARMER, BUYER, SUPPLIER}),
        (reverse("web:orders"), {FARMER, BUYER, SUPPLIER}),
        (reverse("web:prices"), ALL),
        (reverse("web:assistant"), {FARMER}),
        (reverse("web:assistant-conversation", args=[world["conversation"].pk]), {FARMER}),
        (reverse("web:notifications"), ALL),
    ]


def test_every_screen_by_profile_prd_16_1(client, users, world, plot):
    for url, allowed in screens(world, plot):
        anon = client.get(url)
        assert anon.status_code == 302 and anon["Location"].startswith("/entrar/"), url
        for profile, user in users.items():
            client.force_login(user)
            status = client.get(url).status_code
            if profile in allowed:
                # a fila/ecrãs de objetos do agricultor só existem para o dono
                assert status == 200, (url, profile, status)
            else:
                assert status in (403, 404), (url, profile, status)
        client.logout()


def test_navigation_hides_field_notebook_from_supplier_prd_16_1(client, supplier, farmer):
    client.force_login(supplier)
    body = client.get(reverse("web:dashboard")).content.decode()
    assert "/mercado/" in body and "/campo/" not in body and "/diagnostico/" not in body
    client.force_login(farmer)
    assert "/campo/" in client.get(reverse("web:dashboard")).content.decode()


def test_other_farmer_objects_are_404(client, other_farmer, world, plot):
    client.force_login(other_farmer)
    assert client.get(reverse("web:farm-detail", args=[plot.farm_id])).status_code == 404
    assert client.get(reverse("web:season-detail", args=[world["season"].pk])).status_code == 404
    assert client.get(reverse("web:assistant-conversation", args=[world["conversation"].pk])).status_code == 404


def test_domain_errors_shown_in_forms_prd_16_2(client, farmer, world, huambo):
    client.force_login(farmer)
    url = reverse("web:season-detail", args=[world["season"].pk])
    data = {"action": "activity", "kind": "weeding", "date": "2026-12-01", "cost_kz": "-5", "labor_days": "0"}
    r = client.post(url, data, HTTP_HX_REQUEST="true")
    assert "não pode ser negativo" in r.content.decode()
    r = client.post(
        reverse("web:farm-detail", args=[world["season"].plot.farm_id]),
        {"name": "Zero", "area_ha": "0", "irrigation": "rainfed"},
    )
    assert "A área da parcela tem de ser maior que zero." in r.content.decode()
    world["season"].status = "lost"
    world["season"].save()
    r = client.post(
        url, {"action": "harvest", "date": "2027-03-01", "quantity_kg": "10", "lost_kg": "0", "quality": "A"}
    )
    assert "Não é possível registar colheita numa campanha perdida." in r.content.decode()


def test_register_duplicate_phone_message_prd_16_2(client, farmer):
    data = {"full_name": "X", "phone": "923000001", "account_type": "farmer", "password": "Campo-Verde-2026"}
    r = client.post(reverse("web:register"), data)
    assert "Já existe uma conta com este telefone." in r.content.decode()


def test_unverified_publish_message_prd_16_2(client, huambo):
    user = make_user(phone="+244923000070", phone_verified_at=None)
    client.force_login(user)
    r = client.post(
        reverse("web:my-listings"),
        {"kind": "product", "title": "Milho", "quantity": "5", "unit": "kg", "province": huambo.id},
    )
    assert "Confirme o seu número de telefone" in r.content.decode()


CDN = re.compile(r'<(?:script|link|img)[^>]+(?:src|href)="(?:https?:)?//', re.I)


def test_no_cdn_dependencies_prd_16_3(client, users, world, plot):
    for url, allowed in screens(world, plot):
        client.force_login(users[sorted(allowed)[0]])
        body = client.get(url).content.decode()
        assert not CDN.search(body), url
    client.logout()
    for url in (reverse("web:home"), reverse("web:login"), reverse("web:register")):
        assert not CDN.search(client.get(url).content.decode())
    for template in Path("templates").rglob("*.html"):
        text = template.read_text(encoding="utf-8")
        assert not CDN.search(text) and "cdn" not in text.lower(), template
    assert Path("static/vendor/htmx.min.js").exists() and Path("static/fonts/inter-latin-400-normal.woff2").exists()


# ---------- fluxos ----------


def test_register_login_and_otp_flow(client):
    data = {
        "full_name": "Maria Kiala",
        "phone": "923 111 222",
        "account_type": "farmer",
        "password": "Campo-Verde-2026",
    }
    r = client.post(reverse("web:register"), data)
    assert r.status_code == 302 and r["Location"] == reverse("web:otp")
    client.post(reverse("web:otp"), {"action": "request"})
    code = re.search(r"\b(\d{6})\b", FakeSmsGateway.outbox[-1]["text"]).group(1)
    r = client.post(reverse("web:otp"), {"action": "verify", "code": code})
    assert r.status_code == 302 and User.objects.get(phone="+244923111222").phone_verified
    r = client.post(reverse("web:otp"), {"action": "verify", "code": "000000"})
    assert "Não há nenhum código ativo" in r.content.decode()
    client.post(reverse("web:logout"))
    r = client.post(reverse("web:login"), {"username": "923111222", "password": "Campo-Verde-2026"})
    assert r.status_code == 302 and r["Location"] == reverse("web:dashboard")
    assert client.get(reverse("web:home"))["Location"] == reverse("web:dashboard")
    assert client.get(reverse("web:register")).status_code == 302


def test_login_invalid_phone_and_rate_limit(client):
    r = client.post(reverse("web:login"), {"username": "12", "password": "x"})
    assert "Número inválido" in r.content.decode()
    for _ in range(10):
        client.post(reverse("web:login"), {"username": "923999999", "password": "errada"})
    r = client.post(reverse("web:login"), {"username": "923999999", "password": "errada"})
    assert "Demasiadas tentativas" in r.content.decode()


def test_field_notebook_flow(client, farmer, huambo, maize):
    client.force_login(farmer)
    r = client.post(reverse("web:farm-list"), {"name": "Lavra Nova", "province": huambo.id})
    farm = Farm.objects.get(name="Lavra Nova")
    assert r["Location"] == reverse("web:farm-detail", args=[farm.pk]) and farm.source == "web"
    client.post(reverse("web:farm-detail", args=[farm.pk]), {"name": "P1", "area_ha": "2", "irrigation": "rainfed"})
    plot = Plot.objects.get(farm=farm)
    r = client.post(
        reverse("web:season-create", args=[plot.pk]),
        {"crop": maize.id, "planting_date": "2026-12-01", "expected_harvest_date": "2026-11-01"},
    )
    assert r.status_code == 400 and "A colheita prevista não pode ser antes da sementeira." in r.content.decode()
    r = client.post(reverse("web:season-create", args=[plot.pk]), {"crop": maize.id, "planting_date": "2026-12-01"})
    season = Season.objects.get(plot=plot)
    url = reverse("web:season-detail", args=[season.pk])
    r = client.post(
        url,
        {"action": "activity", "kind": "weeding", "date": "2026-12-05", "cost_kz": "10000", "labor_days": "2"},
        HTTP_HX_REQUEST="true",
    )
    assert 'id="atividades"' in r.content.decode() and Activity.objects.count() == 1
    client.post(
        url,
        {
            "action": "harvest",
            "date": "2027-03-01",
            "quantity_kg": "3000",
            "lost_kg": "0",
            "quality": "A",
            "close": "on",
        },
    )
    assert Harvest.objects.count() == 1 and Season.objects.get().status == "harvested"
    assert "1 500,00 kg/ha" in client.get(url).content.decode()
    r = client.post(url, {"action": "lost"})
    assert Season.objects.get().status == "harvested"


def test_mark_lost_via_web(client, farmer, world):
    client.force_login(farmer)
    url = reverse("web:season-detail", args=[world["season"].pk])
    client.post(url, {"action": "lost", "reason": "Seca"})
    assert Season.objects.get().status == "lost"


def _image():
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), (40, 140, 60)).save(buf, format="JPEG")
    return SimpleUploadedFile("folha.jpg", buf.getvalue(), content_type="image/jpeg")


def test_diagnosis_upload_and_review_via_web(client, farmer, agronomist, oncommit):
    client.force_login(farmer)
    r = client.post(reverse("web:diagnosis"), {"image": _image()})
    assert r.status_code == 302 and Diagnosis.objects.get().status == "pending_review"
    r = client.post(reverse("web:diagnosis"), {"image": SimpleUploadedFile("x.jpg", b"nao", "image/jpeg")})
    assert r.status_code == 200 and Diagnosis.objects.count() == 1
    client.force_login(agronomist)
    assert "Fotografia enviada" in client.get(reverse("web:review-queue")).content.decode()
    d = Diagnosis.objects.get()
    client.post(reverse("web:review", args=[d.pk]), {"pest": "nao-existe"})
    with oncommit():
        client.post(reverse("web:review", args=[d.pk]), {"pest": "tuta-absoluta", "notes": "Confirmado."})
    assert Diagnosis.objects.get().status == "corrected"
    client.force_login(farmer)
    assert "Traça-do-tomateiro" in client.get(reverse("web:diagnosis")).content.decode()


def test_market_flow_via_web(client, farmer, buyer, huambo, maize):
    client.force_login(farmer)
    client.post(
        reverse("web:my-listings"),
        {
            "kind": "product",
            "title": "Lote LX-1",
            "quantity": "100",
            "unit": "kg",
            "price_kz": "500",
            "province": huambo.id,
        },
    )
    listing = Listing.objects.get(title="Lote LX-1")
    client.force_login(buyer)
    r = client.get(reverse("web:market"), {"q": "LX-1", "province": huambo.id}, HTTP_HX_REQUEST="true")
    assert (
        'id="resultados"' in r.content.decode()
        and "Lote LX-1" in r.content.decode()
        and "<html" not in r.content.decode()
    )
    assert "Lote LX-1" not in client.get(reverse("web:market"), {"kind": "demand"}).content.decode()
    client.post(reverse("web:listing-detail", args=[listing.pk]), {"quantity": "100", "price_kz": "480"})
    r = client.post(reverse("web:listing-detail", args=[listing.pk]), {"quantity": "900", "price_kz": "480"})
    offer = Offer.objects.get(quantity=100)
    client.force_login(farmer)
    assert "480,00 Kz" in client.get(reverse("web:my-listings")).content.decode()
    client.post(reverse("web:offer-decision", args=[offer.pk, "aceitar"]))
    assert Order.objects.count() == 1 and Listing.objects.get().status == "closed"
    r = client.post(reverse("web:offer-decision", args=[offer.pk, "recusar"]), follow=True)
    assert "já não está pendente" in r.content.decode()
    assert "Lote LX-1" in client.get(reverse("web:orders")).content.decode()
    client.force_login(buyer)
    assert client.get(reverse("web:listing-detail", args=[listing.pk])).status_code == 404  # fechado


def test_prices_assistant_notifications_account(client, farmer, agent, huambo, maize, oncommit):
    PricePoint.objects.create(
        crop=maize, province=huambo, market="Praça", price_kz=250, observed_on=date.today(), source="agent"
    )
    client.force_login(farmer)
    r = client.get(reverse("web:prices"), {"crop": maize.id, "province": huambo.id})
    assert "Mediana" in r.content.decode() and "250,00 Kz" in r.content.decode()
    ingest_document(
        title="Ficha teste", text="Texto de ensaio sobre girassolário.", source="Fonte", validated_by="Eng."
    )
    r = client.post(reverse("web:assistant"), {"question": "girassolário?"}, HTTP_HX_REQUEST="true")
    assert "Ficha teste" in r.content.decode() and 'id="conversa"' in r.content.decode()
    conv = Conversation.objects.get()
    client.post(reverse("web:assistant-conversation", args=[conv.pk]), {"question": "e mais?"})
    assert conv.messages.count() == 4
    n = notify(recipient=farmer, template="generic", context={"message": "Olá produtor"}, external=False)[0]
    assert ">1<" in client.get(reverse("web:dashboard")).content.decode()  # contador de não lidas
    r = client.post(reverse("web:notification-read", args=[n.pk]), HTTP_HX_REQUEST="true")
    assert "Olá produtor" in r.content.decode() and Notification.objects.get().read_at
    notify(recipient=farmer, template="generic", context={"message": "Outra"}, external=False)
    client.post(reverse("web:notifications-read-all"))
    assert not Notification.objects.filter(read_at__isnull=True).exists()
    client.post(reverse("web:notification-read", args=[n.pk]))
    org = Organization.objects.create(name="Banco Parceiro", kind="financial")
    client.post(reverse("web:account"), {"action": "profile", "full_name": "Novo Nome", "preferred_language": "pt"})
    client.post(reverse("web:account"), {"action": "consent", "scope": "credit", "granted_to": org.pk})
    consent = Consent.objects.get()
    client.post(reverse("web:consent-revoke", args=[consent.pk]))
    with oncommit():
        client.post(reverse("web:account"), {"action": "export"})
    body = client.get(reverse("web:account")).content.decode()
    assert "Novo Nome" in body and "Revogado" in body and "Descarregar" in body
    assert DataExport.objects.get().status == "ready"


def test_number_filter_ag06():
    from apps.core.templatetags.agrointel import num

    assert num("1250") == "1 250" and num(1500.5, 2) == "1 500,50" and num(None) == "—"
    assert num("abc") == "abc" and num("-0.25") == "-0,25"
