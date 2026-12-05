"""Migração de dados: valores congelados aqui (não importados) para a migração nunca mudar."""

from django.db import migrations

PROVINCES = [('bengo', 'Bengo'),
 ('benguela', 'Benguela'),
 ('bie', 'Bié'),
 ('cabinda', 'Cabinda'),
 ('cuando', 'Cuando'),
 ('cubango', 'Cubango'),
 ('cuanza-norte', 'Cuanza Norte'),
 ('cuanza-sul', 'Cuanza Sul'),
 ('cunene', 'Cunene'),
 ('huambo', 'Huambo'),
 ('huila', 'Huíla'),
 ('icolo-e-bengo', 'Icolo e Bengo'),
 ('luanda', 'Luanda'),
 ('lunda-norte', 'Lunda Norte'),
 ('lunda-sul', 'Lunda Sul'),
 ('malanje', 'Malanje'),
 ('moxico', 'Moxico'),
 ('moxico-leste', 'Moxico Leste'),
 ('namibe', 'Namibe'),
 ('uige', 'Uíge'),
 ('zaire', 'Zaire')]


def seed(apps, schema_editor):
    Province = apps.get_model("geo", "Province")
    for code, name in PROVINCES:
        Province.objects.update_or_create(code=code, defaults={"name": name})


def unseed(apps, schema_editor):
    apps.get_model("geo", "Province").objects.filter(code__in=[c for c, _ in PROVINCES]).delete()


class Migration(migrations.Migration):
    dependencies = [("geo", "0001_initial")]
    operations = [migrations.RunPython(seed, unseed)]
