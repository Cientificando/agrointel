from datetime import date

import pytest
from django.urls import reverse

from apps.prices.models import PricePoint
from apps.seasons.models import Harvest, Season
from apps.ussd.domain import menus
from tests.conftest import make_user

pytestmark = pytest.mark.django_db
URL = "/webhooks/ussd/"
TOKEN = {"HTTP_X_USSD_TOKEN": "token-ussd-teste"}


def dial(client, text="", phone="+244923000001", session="s1", **extra):
    headers = {**TOKEN, **extra}
    return client.post(
        URL, {"sessionId": session, "serviceCode": "*123#", "phoneNumber": phone, "text": text}, **headers
    )


@pytest.fixture
def active_season(farmer, plot, maize, huambo):
    farmer.province = huambo
    farmer.save()
    return Season.objects.create(plot=plot, crop=maize, status="active")


def test_flag_off_and_token_required(client, farmer, flags):
    assert dial(client).status_code == 404
    flags("ussd")
    assert client.post(URL, {"sessionId": "s", "phoneNumber": "1", "text": ""}).status_code == 403
    assert dial(client, HTTP_X_USSD_TOKEN="errado").status_code == 403
    ok = client.post(f"{URL}?token=token-ussd-teste", {"sessionId": "s", "phoneNumber": farmer.phone, "text": ""})
    assert ok.status_code == 200 and ok.content.decode().startswith("CON AgroIntel")
    assert dial(client, session="").status_code == 400


def test_every_screen_has_at_most_182_chars_prd_22_1(client, farmer, active_season, maize, huambo, flags):
    flags("ussd")
    PricePoint.objects.create(
        crop=maize, province=huambo, market="Praça", price_kz=1234567, observed_on=date.today(), source="agent"
    )
    milho = option(client, "1", "Milho")
    paths = ["", "1", f"1*{milho}", "1*99", "2", "3", "3*1", "3*1*abc", "3*1*1200", "3*1*1200*2", "0", "9", "3*9"]
    for path in paths:
        body = dial(client, text=path, session=f"s-{path}").content.decode()
        assert len(body) <= 182, (path, len(body), body)
        assert body.startswith(("CON ", "END ")), path
    assert dial(client, phone="+244929999999").content.decode().startswith("END Número não registado")
    long = menus.Reply("x" * 400, end=True).render()
    assert len(long) == 182 and long.endswith("…")


def option(client, path, label):
    """Número da opção `label` no menu mostrado em `path`."""
    for line in dial(client, path, session=f"menu-{path}").content.decode().splitlines():
        number, _, name = line.partition(" ")
        if name == label:
            return int(number)
    raise AssertionError(f"{label} não está no menu")


def test_harvest_registration_creates_ussd_harvest_prd_22_2(client, farmer, active_season, flags):
    flags("ussd")
    assert "Milho - Parcela A" in dial(client, "3").content.decode()
    assert "Quantidade colhida" in dial(client, "3*1").content.decode()
    assert "Confirmar 1\u00a0200 kg de Milho?" in dial(client, "3*1*1200").content.decode()
    body = dial(client, "3*1*1200*1").content.decode()
    assert body.startswith("END Colheita registada")
    harvest = Harvest.objects.get()
    assert harvest.source == "ussd" and harvest.quantity_kg == 1200 and harvest.season == active_season
    dial(client, "3*1*1200*1")  # o agregador repete o pedido: não duplica
    assert Harvest.objects.count() == 1
    dial(client, "3*1*500*2", session="s2")
    assert Harvest.objects.count() == 1


def test_prices_and_alerts_menus(client, farmer, active_season, maize, huambo, flags):
    flags("ussd")
    first = dial(client, "1").content.decode().splitlines()[1].split(" ", 1)[1]
    assert f"Sem preços de {first}" in dial(client, "1*1").content.decode()
    PricePoint.objects.create(
        crop=maize, province=huambo, market="Praça", price_kz=250, observed_on=date.today(), source="agent"
    )
    assert option(client, "1", "Milho") == 1  # culturas com preços recentes na província aparecem primeiro
    assert "mediana 250,00" in dial(client, "1*1").content.decode()
    assert "Sem alertas ativos" in dial(client, "2").content.decode()


def test_no_active_season(client, other_farmer, flags):
    flags("ussd")
    assert "Não tem campanhas em curso" in dial(client, "3", phone=other_farmer.phone).content.decode()


def test_simulator_staff_only(client, farmer, active_season, flags):
    url = reverse("ussd-simulator")
    flags("ussd")
    client.force_login(farmer)
    assert client.get(url).status_code == 302  # não é equipa → login do admin
    staff = make_user(phone="+244923022222", is_staff=True)
    client.force_login(staff)
    r = client.post(url, {"phone": farmer.phone, "text": "", "session": "sim-1"})
    assert r.status_code == 200 and "CON AgroIntel" in r.content.decode()
