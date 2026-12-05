from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.farms.models import Crop, Farm, Plot
from apps.geo.models import Province


def make_user(phone="+244923000001", account_type="farmer", **extra) -> User:
    """Utilizador de teste com telefone já verificado (PRD-01.4), salvo `phone_verified_at=None`."""
    extra.setdefault("phone_verified_at", timezone.now())
    return User.objects.create_user(
        phone=phone,
        password="Senha-forte-123",
        full_name=extra.pop("full_name", "Utilizador Teste"),
        account_type=account_type,
        **extra,
    )


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def farmer(db):
    return make_user()


@pytest.fixture
def other_farmer(db):
    return make_user(phone="+244923000002", full_name="Outro Produtor")


@pytest.fixture
def buyer(db):
    return make_user(phone="+244923000003", account_type="buyer", full_name="Compradora Lda")


@pytest.fixture
def supplier(db):
    return make_user(phone="+244923000004", account_type="supplier", full_name="Insumos SA")


@pytest.fixture
def agronomist(db):
    return make_user(phone="+244923000005", account_type="agronomist", full_name="Eng.ª Técnica")


@pytest.fixture
def agent(db):
    return make_user(phone="+244923000006", account_type="agent", full_name="Agente de Campo")


@pytest.fixture
def huambo(db):
    return Province.objects.get(code="huambo")


@pytest.fixture
def maize(db):
    return Crop.objects.get(code="milho")


@pytest.fixture
def farm(farmer, huambo):
    return Farm.objects.create(owner=farmer, name="Fazenda Esperança", province=huambo)


@pytest.fixture
def plot(farm):
    return Plot.objects.create(farm=farm, name="Parcela A", area_ha=Decimal("2.000"))


def auth(client: APIClient, user: User) -> APIClient:
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def flags(db):
    """ADR-011: liga feature flags num teste (`flags("payments", "orders_full")`)."""
    from apps.core.models import FeatureFlag

    def _enable(*keys: str) -> None:
        for key in keys:
            FeatureFlag.objects.update_or_create(key=key, defaults={"is_active": True})

    return _enable


@pytest.fixture
def oncommit(django_capture_on_commit_callbacks):
    """Executa os callbacks `on_commit` (eventos de domínio, PRD-08.7) dentro do teste."""
    return lambda: django_capture_on_commit_callbacks(execute=True)


@pytest.fixture(autouse=True)
def _reset_fake_gateways():
    from apps.messaging.infrastructure.gateways import FakeNotificationGateway, FakeSmsGateway

    FakeNotificationGateway.reset()
    FakeSmsGateway.reset()
    yield
    FakeNotificationGateway.reset()
    FakeSmsGateway.reset()


@pytest.fixture(autouse=True)
def _reset_weather_and_cache():
    from django.core.cache import cache

    from apps.climate.infrastructure.weather import FakeWeatherProvider

    FakeWeatherProvider.reset()
    cache.clear()
    yield
    FakeWeatherProvider.reset()
