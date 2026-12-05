"""Migração de dados: as quatro regras do AG-04 §3. Valores congelados aqui."""

from django.db import migrations

RULES = [
    {
        "code": "nao-pulverizar",
        "name": "Não pulverizar",
        "kind": "rain_24h",
        "severity": "warning",
        "params": {"threshold_mm": 5, "hours": 24},
        "message": "Evite pulverizar amanhã: chuva prevista.",
        "crop_category": None,
        "crop_codes": [],
    },
    {
        "code": "stress-termico",
        "name": "Stress térmico",
        "kind": "heat_streak",
        "severity": "warning",
        "params": {"threshold_c": 35, "days": 3},
        "message": "Calor forte nos próximos dias: rega e sombreamento para hortícolas.",
        "crop_category": "vegetable",
        "crop_codes": [],
    },
    {
        "code": "risco-fungos",
        "name": "Risco de fungos",
        "kind": "fungal_risk",
        "severity": "warning",
        "params": {"humidity_pct": 85, "min_c": 18, "max_c": 28, "hours": 48},
        "message": "Humidade alta e tempo ameno: vigiar míldio no tomate.",
        "crop_category": None,
        "crop_codes": ["tomate"],
    },
    {
        "code": "pressao-praga",
        "name": "Pressão de praga",
        "kind": "pest_pressure",
        "severity": "critical",
        "params": {"count": 5, "days": 7},
        "message": "Alerta de praga ativa na zona",
        "crop_category": None,
        "crop_codes": [],
    },
]


def seed(apps, schema_editor):
    AlertRule = apps.get_model("climate", "AlertRule")
    Crop = apps.get_model("farms", "Crop")
    for spec in RULES:
        spec = dict(spec)
        category, codes = spec.pop("crop_category"), spec.pop("crop_codes")
        rule, _ = AlertRule.objects.update_or_create(code=spec.pop("code"), defaults=spec)
        crops = Crop.objects.none()
        if category:
            crops = Crop.objects.filter(category=category)
        elif codes:
            crops = Crop.objects.filter(code__in=codes)
        rule.crops.set(crops)


def unseed(apps, schema_editor):
    apps.get_model("climate", "AlertRule").objects.filter(code__in=[r["code"] for r in RULES]).delete()


class Migration(migrations.Migration):
    dependencies = [("climate", "0001_initial"), ("farms", "0002_seed_crops")]
    operations = [migrations.RunPython(seed, unseed)]
