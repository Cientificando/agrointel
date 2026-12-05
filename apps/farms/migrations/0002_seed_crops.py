"""Migração de dados: valores congelados aqui (não importados) para a migração nunca mudar."""

from django.db import migrations

CROPS = [('milho', 'Milho', 'Zea mays', 'cereal', 120),
 ('arroz', 'Arroz', 'Oryza sativa', 'cereal', 130),
 ('massambala', 'Massambala (sorgo)', 'Sorghum bicolor', 'cereal', 110),
 ('massango', 'Massango (milheto)', 'Pennisetum glaucum', 'cereal', 100),
 ('feijao', 'Feijão', 'Phaseolus vulgaris', 'legume', 90),
 ('amendoim', 'Amendoim', 'Arachis hypogaea', 'legume', 120),
 ('soja', 'Soja', 'Glycine max', 'legume', 110),
 ('mandioca', 'Mandioca', 'Manihot esculenta', 'tuber', 365),
 ('batata-doce', 'Batata-doce', 'Ipomoea batatas', 'tuber', 120),
 ('batata-rena', 'Batata-rena', 'Solanum tuberosum', 'tuber', 100),
 ('tomate', 'Tomate', 'Solanum lycopersicum', 'vegetable', 110),
 ('cebola', 'Cebola', 'Allium cepa', 'vegetable', 120),
 ('couve', 'Couve', 'Brassica oleracea', 'vegetable', 80),
 ('banana', 'Banana', 'Musa spp.', 'fruit', None),
 ('cafe', 'Café', 'Coffea canephora', 'cash', None)]


def seed(apps, schema_editor):
    Crop = apps.get_model("farms", "Crop")
    for code, name, scientific, category, cycle in CROPS:
        Crop.objects.update_or_create(
            code=code,
            defaults={"name": name, "scientific_name": scientific, "category": category, "typical_cycle_days": cycle},
        )


def unseed(apps, schema_editor):
    apps.get_model("farms", "Crop").objects.filter(code__in=[c[0] for c in CROPS]).delete()


class Migration(migrations.Migration):
    dependencies = [("farms", "0001_initial")]
    operations = [migrations.RunPython(seed, unseed)]
