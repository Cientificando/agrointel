"""Adaptadores da porta WeatherProvider."""

from datetime import date, datetime
from typing import ClassVar

from django.conf import settings
from django.utils.module_loading import import_string

from apps.climate.domain.ports import Forecast, HourlyPoint, WeatherProvider
from apps.core.infrastructure.http import Transport, request_json

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"


class WeatherUnavailable(Exception):
    pass


class FakeWeatherProvider:
    """Determinístico (tempo ameno e seco). Os testes podem definir `scenario` e contar `calls`."""

    scenario: ClassVar[Forecast | None] = None
    calls: ClassVar[int] = 0
    daily_rain_mm: ClassVar[float] = 3.0  # série Fake de chuva observada (F3.3)

    def forecast(self, latitude: float, longitude: float) -> Forecast:
        FakeWeatherProvider.calls += 1
        if FakeWeatherProvider.scenario is not None:
            return FakeWeatherProvider.scenario
        start = datetime(2027, 1, 1)
        hourly = tuple(
            HourlyPoint(
                time=start.replace(hour=h % 24, day=1 + h // 24),
                temperature_c=24.0,
                humidity_pct=60.0,
                precipitation_mm=0.0,
            )
            for h in range(72)
        )
        daily = tuple((date(2027, 1, 1 + d), 28.0) for d in range(3))
        return Forecast(latitude=latitude, longitude=longitude, hourly=hourly, daily_max_c=daily)

    def rainfall(self, latitude: float, longitude: float, start: date, end: date) -> list[tuple[date, float]]:
        days = (end - start).days + 1
        return [(date.fromordinal(start.toordinal() + i), FakeWeatherProvider.daily_rain_mm) for i in range(days)]

    @classmethod
    def reset(cls) -> None:
        cls.scenario, cls.calls, cls.daily_rain_mm = None, 0, 3.0


class OpenMeteoProvider:
    """Open-Meteo (gratuito, sem chave). Previsão horária e máximas diárias, fuso Africa/Luanda."""

    def __init__(self, transport: Transport = request_json, forecast_days: int = 4) -> None:
        self.transport, self.forecast_days = transport, forecast_days

    def forecast(self, latitude: float, longitude: float) -> Forecast:
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "hourly": "temperature_2m,relative_humidity_2m,precipitation",
            "daily": "temperature_2m_max",
            "forecast_days": self.forecast_days,
            "timezone": "Africa/Luanda",
        }
        status, body = self.transport("GET", OPEN_METEO_URL, params=params)
        if status != 200 or not isinstance(body, dict):
            raise WeatherUnavailable(f"Open-Meteo respondeu HTTP {status}.")
        try:
            h, d = body["hourly"], body["daily"]
            hourly = tuple(
                HourlyPoint(
                    time=datetime.fromisoformat(t),
                    temperature_c=float(temp if temp is not None else 0),
                    humidity_pct=float(hum if hum is not None else 0),
                    precipitation_mm=float(rain or 0),
                )
                for t, temp, hum, rain in zip(
                    h["time"], h["temperature_2m"], h["relative_humidity_2m"], h["precipitation"], strict=True
                )
            )
            daily = tuple(
                (date.fromisoformat(t), float(v))
                for t, v in zip(d["time"], d["temperature_2m_max"], strict=True)
                if v is not None
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise WeatherUnavailable("Resposta do Open-Meteo em formato inesperado.") from exc
        return Forecast(latitude=latitude, longitude=longitude, hourly=hourly, daily_max_c=daily)


class OpenMeteoArchive:
    """Chuva diária observada pelo arquivo do Open-Meteo (`precipitation_sum`), fuso Africa/Luanda."""

    def __init__(self, transport: Transport = request_json) -> None:
        self.transport = transport

    def rainfall(self, latitude: float, longitude: float, start: date, end: date) -> list[tuple[date, float]]:
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "daily": "precipitation_sum",
            "timezone": "Africa/Luanda",
        }
        status, body = self.transport("GET", OPEN_METEO_ARCHIVE_URL, params=params)
        if status != 200 or not isinstance(body, dict):
            raise WeatherUnavailable(f"Open-Meteo (arquivo) respondeu HTTP {status}.")
        try:
            daily = body["daily"]
            return [
                (date.fromisoformat(d), float(mm or 0))
                for d, mm in zip(daily["time"], daily["precipitation_sum"], strict=True)
            ]
        except (KeyError, TypeError, ValueError) as exc:
            raise WeatherUnavailable("Resposta do arquivo do Open-Meteo em formato inesperado.") from exc


def get_rainfall_history():
    """Fake em testes e desenvolvimento sem rede; arquivo Open-Meteo quando WEATHER_PROVIDER é o real."""
    if settings.WEATHER_PROVIDER.endswith("FakeWeatherProvider"):
        return FakeWeatherProvider()
    return OpenMeteoArchive()


def get_weather_provider() -> WeatherProvider:
    provider = import_string(settings.WEATHER_PROVIDER)()
    if not isinstance(provider, WeatherProvider):
        raise TypeError(f"{settings.WEATHER_PROVIDER} não implementa WeatherProvider.")
    return provider
