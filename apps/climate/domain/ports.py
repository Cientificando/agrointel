"""Porta da fonte meteorológica (AG-04 §3)."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class HourlyPoint:
    time: datetime
    temperature_c: float
    humidity_pct: float
    precipitation_mm: float


@dataclass(frozen=True)
class Forecast:
    latitude: float
    longitude: float
    hourly: tuple[HourlyPoint, ...]
    daily_max_c: tuple[tuple[date, float], ...]


@runtime_checkable
class WeatherProvider(Protocol):
    def forecast(self, latitude: float, longitude: float) -> Forecast: ...


@runtime_checkable
class RainfallHistory(Protocol):
    """Chuva diária observada (mm) entre duas datas, inclusive (F3.3)."""

    def rainfall(self, latitude: float, longitude: float, start: date, end: date) -> list[tuple[date, float]]: ...
