"""Planos Pro e Business só com estrutura: preço 0 até ser definido (AG-07 §5). Valores congelados."""

from django.db import migrations

NOTE = "Preço por definir com testes de disposição a pagar no piloto (AG-07 §5)."
PLANS = [
    ("pro", "AgroIntel Pro", ["cooperative_dashboard"]),
    ("business", "AgroIntel Business", ["buyer_dashboard"]),
]


def seed(apps, schema_editor):
    Plan = apps.get_model("subscriptions", "Plan")
    Entitlement = apps.get_model("subscriptions", "Entitlement")
    for code, name, features in PLANS:
        plan, _ = Plan.objects.get_or_create(code=code, defaults={"name": name, "price_kz": 0, "notes": NOTE})
        for feature in features:
            Entitlement.objects.get_or_create(plan=plan, feature=feature)


def unseed(apps, schema_editor):
    apps.get_model("subscriptions", "Plan").objects.filter(code__in=[p[0] for p in PLANS]).delete()


class Migration(migrations.Migration):
    dependencies = [("subscriptions", "0001_initial")]
    operations = [migrations.RunPython(seed, unseed)]
