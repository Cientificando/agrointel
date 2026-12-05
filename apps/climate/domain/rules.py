"""Motor de regras de alerta (AG-04 §3, ADR-008): funções puras e auditáveis.

Cada avaliação devolve `None` (não dispara) ou o dicionário com os dados que a
originaram, guardado no `Alert`.
"""

from collections.abc import Callable
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from .enums import RuleKind
from .ports import Forecast

# Parâmetros por omissão das quatro regras do AG-04 §3 (o painel pode alterá-los).
DEFAULT_PARAMS: dict[str, dict[str, float]] = {
    RuleKind.RAIN_24H: {"threshold_mm": 5, "hours": 24},
    RuleKind.HEAT_STREAK: {"threshold_c": 35, "days": 3},
    RuleKind.FUNGAL_RISK: {"humidity_pct": 85, "min_c": 18, "max_c": 28, "hours": 48},
    RuleKind.PEST_PRESSURE: {"count": 5, "days": 7},
}


def round_coord(value: float) -> float:
    """Arredonda a 0,1° (cerca de 11 km): explorações vizinhas partilham a mesma previsão."""
    return float(Decimal(str(value)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def _p(kind: str, params: dict[str, Any] | None) -> dict[str, float]:
    return {**DEFAULT_PARAMS[kind], **(params or {})}


def evaluate_rain(forecast: Forecast, params: dict | None = None) -> dict | None:
    p = _p(RuleKind.RAIN_24H, params)
    total = round(sum(h.precipitation_mm for h in forecast.hourly[: int(p["hours"])]), 1)
    if total > p["threshold_mm"]:
        return {"precipitation_mm": total, "hours": int(p["hours"]), "threshold_mm": p["threshold_mm"]}
    return None


def evaluate_heat(forecast: Forecast, params: dict | None = None) -> dict | None:
    p = _p(RuleKind.HEAT_STREAK, params)
    run: list[tuple[str, float]] = []
    best: list[tuple[str, float]] = []
    for day, tmax in forecast.daily_max_c:
        run = [*run, (day.isoformat(), tmax)] if tmax > p["threshold_c"] else []
        if len(run) > len(best):
            best = run
    if len(best) >= p["days"]:
        return {"consecutive_days": len(best), "threshold_c": p["threshold_c"], "days": [list(d) for d in best]}
    return None


def evaluate_fungal(forecast: Forecast, params: dict | None = None) -> dict | None:
    p = _p(RuleKind.FUNGAL_RISK, params)
    streak = best = 0
    for h in forecast.hourly:
        favourable = h.humidity_pct > p["humidity_pct"] and p["min_c"] <= h.temperature_c <= p["max_c"]
        streak = streak + 1 if favourable else 0
        best = max(best, streak)
    if best >= p["hours"]:
        return {"consecutive_hours": best, **{k: p[k] for k in ("humidity_pct", "min_c", "max_c", "hours")}}
    return None


WEATHER_EVALUATORS: dict[str, Callable[[Forecast, dict | None], dict | None]] = {
    RuleKind.RAIN_24H: evaluate_rain,
    RuleKind.HEAT_STREAK: evaluate_heat,
    RuleKind.FUNGAL_RISK: evaluate_fungal,
}


def evaluate(kind: str, forecast: Forecast, params: dict | None = None) -> dict | None:
    return WEATHER_EVALUATORS[kind](forecast, params)


def pest_pressure(count: int, params: dict | None = None) -> dict | None:
    """PRD-05.4: ≥ N diagnósticos revistos da mesma praga no município em D dias."""
    p = _p(RuleKind.PEST_PRESSURE, params)
    if count >= p["count"]:
        return {"confirmed_count": count, "threshold": int(p["count"]), "days": int(p["days"])}
    return None
