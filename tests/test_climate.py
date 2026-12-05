import io
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image

from apps.climate.application import services
from apps.climate.domain import rules
from apps.climate.domain.ports import Forecast, HourlyPoint, WeatherProvider
from apps.climate.infrastructure import weather
from apps.climate.infrastructure.weather import FakeWeatherProvider, OpenMeteoProvider, WeatherUnavailable
from apps.climate.models import Alert, AlertRule, PestObservation
from apps.diagnosis.models import Diagnosis
from apps.farms.models import Crop, Farm, Plot
from apps.geo.models import Municipality
from apps.messaging.models import Notification
from apps.seasons.models import Season
from tests.conftest import auth, make_user

pytestmark = pytest.mark.django_db


def forecast(*, rain=0.0, temp=24.0, humidity=60.0, tmax=(28.0, 28.0, 28.0), hours=72) -> Forecast:
    start = datetime(2027, 1, 1)
    hourly = tuple(HourlyPoint(start + timedelta(hours=h), temp, humidity, rain) for h in range(hours))
    daily = tuple((date(2027, 1, 1) + timedelta(days=i), t) for i, t in enumerate(tmax))
    return Forecast(latitude=-12.8, longitude=15.7, hourly=hourly, daily_max_c=daily)


def located_farm(owner, province, crop, *, lat="-12.776", lon="15.739", municipality=None, status="active"):
    farm = Farm.objects.create(
        owner=owner,
        name="Lavra",
        province=province,
        latitude=Decimal(lat),
        longitude=Decimal(lon),
        municipality=municipality,
    )
    plot = Plot.objects.create(farm=farm, name="P", area_ha=Decimal("1"))
    Season.objects.create(plot=plot, crop=crop, status=status)
    return farm


# ---------- regras puras (PRD-05.2) ----------


def test_rain_rule_prd_05_2():
    assert rules.evaluate("rain_24h", forecast(rain=0.1)) is None
    data = rules.evaluate("rain_24h", forecast(rain=0.3))
    assert data == {"precipitation_mm": 7.2, "hours": 24, "threshold_mm": 5}


def test_heat_rule_needs_three_consecutive_days():
    assert rules.evaluate_heat(forecast(tmax=(36, 36, 30, 36))) is None
    data = rules.evaluate_heat(forecast(tmax=(30, 36, 37, 38)))
    assert data["consecutive_days"] == 3 and data["days"][0] == ["2027-01-02", 36]


def test_fungal_rule_48h():
    assert rules.evaluate_fungal(forecast(humidity=90, temp=22, hours=47)) is None
    assert rules.evaluate_fungal(forecast(humidity=90, temp=22, hours=48))["consecutive_hours"] == 48
    assert rules.evaluate_fungal(forecast(humidity=90, temp=30)) is None


def test_pest_pressure_threshold_and_rounding():
    assert rules.pest_pressure(4) is None
    assert rules.pest_pressure(5) == {"confirmed_count": 5, "threshold": 5, "days": 7}
    assert rules.round_coord(-12.776) == -12.8 and rules.round_coord(15.75) == 15.8


def test_four_ag04_rules_seeded():
    assert set(AlertRule.objects.values_list("code", flat=True)) == {
        "nao-pulverizar",
        "stress-termico",
        "risco-fungos",
        "pressao-praga",
    }
    assert list(AlertRule.objects.get(code="risco-fungos").crops.values_list("code", flat=True)) == ["tomate"]


# ---------- cache (PRD-05.1) ----------


def test_forecast_cached_per_rounded_coordinates_prd_05_1():
    services.get_forecast(-12.776, 15.739)
    services.get_forecast(-12.781, 15.744)  # mesma célula de 0,1°
    assert FakeWeatherProvider.calls == 1
    services.get_forecast(-11.0, 15.7)
    assert FakeWeatherProvider.calls == 2


# ---------- motor e envio (PRD-05.2, PRD-05.3) ----------


def test_rain_alert_with_source_data_only_for_active_seasons_prd_05_2_prd_05_3(
    farmer, other_farmer, huambo, maize, oncommit
):
    FakeWeatherProvider.scenario = forecast(rain=0.5)
    active = located_farm(farmer, huambo, maize)
    located_farm(other_farmer, huambo, maize, status="planned")  # sem campanha ativa
    no_coords = make_user(phone="+244923000099")
    farm = Farm.objects.create(owner=no_coords, name="Sem GPS", province=huambo)
    Season.objects.create(plot=Plot.objects.create(farm=farm, name="P", area_ha=1), crop=maize, status="active")
    with oncommit():
        assert services.run_weather_alerts() == 1
    alert = Alert.objects.get()
    assert alert.rule.code == "nao-pulverizar" and alert.farm == active
    assert alert.data["precipitation_mm"] == 12.0 and alert.data["latitude"] == -12.8
    assert list(alert.recipients.all()) == [farmer]
    assert Notification.objects.filter(
        recipient=farmer, template="weather_alert", channel="whatsapp", status="sent"
    ).exists()
    assert not Notification.objects.filter(recipient=other_farmer).exists()
    with oncommit():
        assert services.run_weather_alerts() == 0  # idempotente no mesmo dia


def test_crop_specific_rule_only_for_matching_crop(farmer, huambo, maize):
    FakeWeatherProvider.scenario = forecast(humidity=95, temp=22)
    located_farm(farmer, huambo, maize)
    assert services.run_weather_alerts() == 0  # risco de fungos é só para tomate
    located_farm(farmer, huambo, Crop.objects.get(code="tomate"), lat="-11.5", lon="16.0")
    assert services.run_weather_alerts() == 1


def test_provider_failure_skips_farm(farmer, huambo, maize, settings):
    located_farm(farmer, huambo, maize)

    class Down:
        def forecast(self, latitude, longitude):
            raise WeatherUnavailable("x")

    assert services.run_weather_alerts(provider=Down()) == 0


def test_periodic_task_scheduled_every_6h(settings):
    from apps.climate.tasks import evaluate_weather_alerts

    assert settings.CELERY_BEAT_SCHEDULE["climate-weather-alerts"]["schedule"] == 21600
    assert evaluate_weather_alerts.delay().get() == 0


# ---------- pressão de praga (PRD-05.4) ----------


def _image():
    buf = io.BytesIO()
    Image.new("RGB", (8, 8)).save(buf, format="JPEG")
    return SimpleUploadedFile("f.jpg", buf.getvalue(), content_type="image/jpeg")


def test_pest_pressure_alert_after_5_reviews_prd_05_4(
    api, farmer, agronomist, huambo, maize, settings, tmp_path, oncommit
):
    settings.MEDIA_ROOT = tmp_path
    bailundo = Municipality.objects.create(province=huambo, name="Bailundo")
    farm = located_farm(farmer, huambo, maize, municipality=bailundo)
    season = farm.plots.get().seasons.get()
    neighbour = make_user(phone="+244923000077")
    located_farm(neighbour, huambo, maize, municipality=bailundo)
    auth(api, agronomist)
    for i in range(5):
        d = Diagnosis.objects.create(owner=farmer, image=_image(), season=season)
        with oncommit():
            api.post(f"/api/v1/diagnosis/{d.id}/review/", {"pest": "lagarta-do-cartucho"}, format="json")
        assert Alert.objects.count() == (1 if i == 4 else 0)
    alert = Alert.objects.get()
    assert alert.pest_code == "lagarta-do-cartucho" and alert.municipality == bailundo
    assert alert.data["confirmed_count"] == 5 and alert.severity == "critical"
    assert set(alert.recipients.all()) == {farmer, neighbour}
    assert "Lagarta-do-cartucho" in alert.message
    # um sexto diagnóstico na mesma semana não duplica o alerta
    with oncommit():
        d = Diagnosis.objects.create(owner=farmer, image=_image(), season=season)
        api.post(f"/api/v1/diagnosis/{d.id}/review/", {"pest": "lagarta-do-cartucho"}, format="json")
    assert Alert.objects.count() == 1 and PestObservation.objects.count() == 6


def test_old_observations_do_not_count_prd_05_4(huambo):
    m = Municipality.objects.create(province=huambo, name="Caála")
    old = timezone.now() - timedelta(days=8)
    for i in range(4):
        services.record_pest_observation(
            diagnosis_id=f"00000000-0000-0000-0000-00000000000{i}",
            pest_code="x",
            pest_name="X",
            province_id=huambo.id,
            municipality_id=m.id,
            now=old,
        )
    assert (
        services.record_pest_observation(
            diagnosis_id="00000000-0000-0000-0000-000000000009",
            pest_code="x",
            pest_name="X",
            province_id=None,
            municipality_id=m.id,
        )
        is None
    )


# ---------- Open-Meteo com transporte simulado ----------

OPEN_METEO_BODY = {
    "hourly": {
        "time": ["2027-01-01T00:00", "2027-01-01T01:00"],
        "temperature_2m": [20.1, None],
        "relative_humidity_2m": [80, 81],
        "precipitation": [0.2, None],
    },
    "daily": {"time": ["2027-01-01"], "temperature_2m_max": [31.5]},
}


def test_open_meteo_adapter():
    calls = []

    def transport(method, url, **kw):
        calls.append((url, kw["params"]))
        return 200, OPEN_METEO_BODY

    provider = OpenMeteoProvider(transport=transport)
    assert isinstance(provider, WeatherProvider)
    fc = provider.forecast(-12.8, 15.7)
    assert calls[0][0] == "https://api.open-meteo.com/v1/forecast"
    assert calls[0][1]["timezone"] == "Africa/Luanda" and calls[0][1]["latitude"] == -12.8
    assert fc.hourly[0].precipitation_mm == 0.2 and fc.hourly[1].precipitation_mm == 0.0
    assert fc.daily_max_c == ((date(2027, 1, 1), 31.5),)


@pytest.mark.parametrize("response", [(500, None), (200, {"hourly": {}})])
def test_open_meteo_errors(response):
    with pytest.raises(WeatherUnavailable):
        OpenMeteoProvider(transport=lambda *a, **k: response).forecast(0, 0)


def test_provider_factory(settings):
    assert isinstance(weather.get_weather_provider(), FakeWeatherProvider)
    settings.WEATHER_PROVIDER = "apps.climate.infrastructure.weather.OpenMeteoProvider"
    assert isinstance(weather.get_weather_provider(), OpenMeteoProvider)
    settings.WEATHER_PROVIDER = "apps.climate.domain.rules.round_coord"
    with pytest.raises(TypeError):
        weather.get_weather_provider()


# ---------- API ----------


def test_alerts_api_isolated(api, farmer, other_farmer, huambo, maize):
    FakeWeatherProvider.scenario = forecast(rain=1)
    located_farm(farmer, huambo, maize)
    services.run_weather_alerts()
    assert api.get("/api/v1/climate/alerts/").status_code == 401
    auth(api, other_farmer)
    assert api.get("/api/v1/climate/alerts/").json()["count"] == 0
    alert = Alert.objects.get()
    assert api.get(f"/api/v1/climate/alerts/{alert.id}/").status_code == 404
    auth(api, farmer)
    assert api.get("/api/v1/climate/alerts/").json()["results"][0]["rule"] == "nao-pulverizar"
    Alert.objects.update(valid_until=timezone.now() - timedelta(hours=1))
    assert api.get("/api/v1/climate/alerts/").json()["count"] == 0
    assert api.get("/api/v1/climate/alerts/?all=true").json()["count"] == 1


def test_forecast_api_and_location_warning(api, farmer, other_farmer, huambo, maize):
    farm = located_farm(farmer, huambo, maize)
    bare = Farm.objects.create(owner=farmer, name="Sem GPS", province=huambo)
    auth(api, farmer)
    r = api.get(f"/api/v1/climate/forecast/?farm={farm.id}")
    assert r.status_code == 200 and r.json()["precipitation_24h_mm"] == 0.0 and len(r.json()["daily"]) == 3
    r = api.get(f"/api/v1/climate/forecast/?farm={bare.id}")
    assert r.status_code == 400 and r.json()["code"] == "farm_without_location"
    assert api.get("/api/v1/climate/forecast/?farm=xyz").status_code == 400
    farms = {f["name"]: f["location_warning"] for f in api.get("/api/v1/farms/").json()["results"]}
    assert farms["Lavra"] is None and farms["Sem GPS"].startswith("Adicione a localização")
    auth(api, other_farmer)
    assert api.get(f"/api/v1/climate/forecast/?farm={farm.id}").status_code == 404
