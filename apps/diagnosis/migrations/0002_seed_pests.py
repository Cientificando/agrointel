"""Migração de dados: valores congelados aqui (não importados) para a migração nunca mudar."""

from django.db import migrations

PESTS = [('lagarta-do-cartucho',
  'Lagarta-do-cartucho',
  'Spodoptera frugiperda',
  'insect',
  ['milho', 'massambala'],
  'Folhas raspadas e furadas, serradura no cartucho, lagartas com Y invertido na cabeça.'),
 ('tuta-absoluta',
  'Traça-do-tomateiro',
  'Tuta absoluta',
  'insect',
  ['tomate'],
  'Galerias translúcidas nas folhas, frutos com orifícios e excrementos.'),
 ('mosca-da-fruta',
  'Mosca-da-fruta',
  'Bactrocera dorsalis',
  'insect',
  ['tomate', 'banana'],
  'Picadas no fruto, polpa amolecida com larvas.'),
 ('ferrugem-do-feijao',
  'Ferrugem do feijoeiro',
  'Uromyces appendiculatus',
  'fungus',
  ['feijao'],
  'Pústulas castanho-avermelhadas na página inferior das folhas.'),
 ('mildio-do-tomateiro',
  'Míldio do tomateiro',
  'Phytophthora infestans',
  'fungus',
  ['tomate', 'batata-rena'],
  'Manchas escuras e oleosas nas folhas, bolor esbranquiçado em tempo húmido.'),
 ('saudavel',
  'Planta saudável',
  '',
  'healthy',
  ['milho', 'feijao', 'tomate'],
  'Sem sintomas visíveis de praga ou doença.')]


def seed(apps, schema_editor):
    Pest = apps.get_model("diagnosis", "Pest")
    Crop = apps.get_model("farms", "Crop")
    for code, name, scientific, kind, crops, symptoms in PESTS:
        pest, _ = Pest.objects.update_or_create(
            code=code, defaults={"name": name, "scientific_name": scientific, "kind": kind, "symptoms": symptoms}
        )
        pest.crops.set(Crop.objects.filter(code__in=crops))


def unseed(apps, schema_editor):
    apps.get_model("diagnosis", "Pest").objects.filter(code__in=[p[0] for p in PESTS]).delete()


class Migration(migrations.Migration):
    dependencies = [("diagnosis", "0001_initial"), ("farms", "0002_seed_crops")]
    operations = [migrations.RunPython(seed, unseed)]
