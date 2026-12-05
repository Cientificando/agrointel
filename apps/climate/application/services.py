"""Casos de uso do clima e alertas (PRD-05)."""

import logging
from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

from apps.climate.domain import rules
from apps.climate.domain.enums import RuleKind
from apps.climate.domain.events import AlertRaised
from apps.climate.domain.ports import Forecast, WeatherProvider
from apps.climate.infrastructure.django.models import Alert, AlertRule, PestObservation
from apps.climate.infrastructure.weather import get_weather_provider
from apps.core.application.events import publish
from apps.core.domain.errors import DomainError
from apps.seasons.application.services import active_farms

logger = logging.getLogger(__name__)

FORECAST_CACHE_SECONDS = 60 * 60
WEATHER_ALERT_VALIDITY = timedelta(hours=24)


def get_forecast(latitude: float, longitude: float, provider: WeatherProvider | None = None) -> Forecast:
    """PRD-05.1: cache por coordenadas arredondadas a 0,1° durante 1 hora."""
    lat, lon = rules.round_coord(latitude), rules.round_coord(longitude)
    key = f"climate:forecast:{lat:.1f}:{lon:.1f}"
    cached = cache.get(key)
    if cached is not None:
        return cached
    forecast = (provider or get_weather_provider()).forecast(lat, lon)
    cache.set(key, forecast, FORECAST_CACHE_SECONDS)
    return forecast


def forecast_for_farm(farm, provider: WeatherProvider | None = None) -> Forecast:
    if farm.latitude is None or farm.longitude is None:
        raise DomainError(
            "Adicione a localização da exploração para ver a previsão e receber alertas de clima.",
            "farm_without_location",
        )
    return get_forecast(float(farm.latitude), float(farm.longitude), provider)


def _raise_alert(
    *,
    rule: AlertRule,
    message: str,
    data: dict,
    dedup_key: str,
    valid_until: datetime,
    recipient_ids: list[str],
    **where,
) -> Alert | None:
    with transaction.atomic():
        alert, created = Alert.objects.get_or_create(
            dedup_key=dedup_key,
            defaults={
                "rule": rule,
                "severity": rule.severity,
                "message": message,
                "data": data,
                "valid_until": valid_until,
                **where,
            },
        )
        if not created:
            return None
        alert.recipients.set(get_user_model().objects.filter(pk__in=recipient_ids))
        if recipient_ids:
            publish(AlertRaised(alert_id=str(alert.pk), recipient_ids=tuple(recipient_ids), message=message))
    return alert


def run_weather_alerts(provider: WeatherProvider | None = None, now: datetime | None = None) -> int:
    """PRD-05.2 / PRD-05.3: avalia as regras para as explorações com campanha ativa e coordenadas."""
    now = now or timezone.now()
    weather_rules = list(
        AlertRule.objects.filter(is_active=True).exclude(kind=RuleKind.PEST_PRESSURE.value).prefetch_related("crops")
    )
    created = 0
    for farm in active_farms():
        if farm.latitude is None or farm.longitude is None:
            logger.info("Exploração %s sem coordenadas: não recebe alertas meteorológicos.", farm.farm_id)
            continue
        try:
            forecast = get_forecast(farm.latitude, farm.longitude, provider)
        except Exception:
            logger.warning("Previsão indisponível para a exploração %s.", farm.farm_id, exc_info=True)
            continue
        for rule in weather_rules:
            rule_crops = {c.pk for c in rule.crops.all()}
            if rule_crops and not rule_crops & farm.crop_ids:
                continue
            data = rules.evaluate(rule.kind, forecast, rule.params)
            if data is None:
                continue
            alert = _raise_alert(
                rule=rule,
                message=rule.message,
                data={**data, "latitude": forecast.latitude, "longitude": forecast.longitude},
                dedup_key=f"{rule.code}:{farm.farm_id}:{timezone.localdate(now).isoformat()}",
                valid_until=now + WEATHER_ALERT_VALIDITY,
                recipient_ids=[farm.owner_id],
                province_id=farm.province_id,
                municipality_id=farm.municipality_id,
                farm_id=farm.farm_id,
            )
            created += alert is not None
    return created


def record_pest_observation(
    *, diagnosis_id: str, pest_code: str, pest_name: str, province_id, municipality_id, now: datetime | None = None
) -> Alert | None:
    """Regista o diagnóstico revisto e avalia a pressão de praga no município (PRD-05.4)."""
    now = now or timezone.now()
    PestObservation.objects.get_or_create(
        diagnosis_id=diagnosis_id,
        defaults={
            "pest_code": pest_code,
            "pest_name": pest_name,
            "province_id": province_id,
            "municipality_id": municipality_id,
            "observed_at": now,
        },
    )
    if municipality_id is None or pest_code == "saudavel":
        return None
    return evaluate_pest_pressure(pest_code=pest_code, pest_name=pest_name, municipality_id=municipality_id, now=now)


def evaluate_pest_pressure(*, pest_code: str, pest_name: str, municipality_id, now: datetime) -> Alert | None:
    alert = None
    for rule in AlertRule.objects.filter(is_active=True, kind=RuleKind.PEST_PRESSURE.value):
        days = int(
            rules.DEFAULT_PARAMS[RuleKind.PEST_PRESSURE]["days"] if "days" not in rule.params else rule.params["days"]
        )
        since = now - timedelta(days=days)
        observations = PestObservation.objects.filter(
            pest_code=pest_code, municipality_id=municipality_id, observed_at__gte=since
        )
        data = rules.pest_pressure(observations.count(), rule.params)
        if data is None:
            continue
        if Alert.objects.filter(
            rule=rule, pest_code=pest_code, municipality_id=municipality_id, created_at__gte=since
        ).exists():
            continue
        first = observations.select_related("municipality").first()
        province_id = first.province_id if first and first.province_id else None
        if province_id is None and first and first.municipality is not None:
            province_id = first.municipality.province_id
        recipients = [f.owner_id for f in active_farms(municipality_id=municipality_id)]
        alert = _raise_alert(
            rule=rule,
            message=f"{rule.message}: {pest_name}.",
            data={**data, "pest_code": pest_code},
            dedup_key=f"{rule.code}:{pest_code}:{municipality_id}:{timezone.localdate(now).isoformat()}",
            valid_until=now + timedelta(days=days),
            recipient_ids=sorted(set(recipients)),
            province_id=province_id,
            municipality_id=municipality_id,
            pest_code=pest_code,
        )
    return alert
