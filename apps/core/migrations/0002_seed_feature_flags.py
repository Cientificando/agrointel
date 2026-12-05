"""Migração de dados (ADR-011): flags de F2/F3, todas desligadas. Valores congelados aqui."""

from django.db import migrations

FLAGS = [
    ("orders_full", "F2 · Encomendas completas (transporte, entrega, cancelamento) e reputação"),
    ("payments", "F2 · Pagamentos por Multicaixa Express"),
    ("traceability", "F2 · Rastreabilidade de lotes com página pública e QR code"),
    ("subscriptions", "F2 · Planos Pro e Business"),
    ("dashboards", "F2 · Painéis de cooperativa, comprador e institucional"),
    ("credit_score", "F3 · Score agrícola e API de parceiros"),
    ("credit", "F3 · Pedidos de crédito a parceiros"),
    ("insurance", "F3 · Seguro paramétrico de clima"),
    ("logistics", "F3 · Pedidos de frete e agrupamento por rota"),
    ("group_buying", "F3 · Compras agregadas de insumos"),
    ("ussd", "F3 · Canal USSD"),
]


def seed(apps, schema_editor):
    FeatureFlag = apps.get_model("core", "FeatureFlag")
    for key, description in FLAGS:
        FeatureFlag.objects.get_or_create(key=key, defaults={"description": description, "is_active": False})


def unseed(apps, schema_editor):
    apps.get_model("core", "FeatureFlag").objects.filter(key__in=[k for k, _ in FLAGS]).delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0001_feature_flags")]
    operations = [migrations.RunPython(seed, unseed)]
