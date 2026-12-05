import pytest
from django.core.management import CommandError, call_command

from apps.geo.models import Municipality

pytestmark = pytest.mark.django_db


def write(tmp_path, text):
    path = tmp_path / "m.csv"
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_load_is_idempotent_prd_02_4(tmp_path, capsys):
    path = write(tmp_path, "province_code,name\nhuambo,Município Teste A\nhuambo,  Município   Teste B \n\n")
    call_command("load_municipalities", path)
    call_command("load_municipalities", path)
    assert Municipality.objects.filter(province__code="huambo").count() == 2
    assert "já existentes: 2" in capsys.readouterr().out
    assert Municipality.objects.filter(name="Município Teste B").exists()


def test_unknown_province_aborts_everything_prd_02_4(tmp_path):
    path = write(tmp_path, "province_code,name\nhuambo,Teste A\natlantida,Teste B\nhuambo,\n")
    with pytest.raises(CommandError) as exc:
        call_command("load_municipalities", path)
    assert "atlantida" in str(exc.value) and "Linha 4" in str(exc.value)
    assert Municipality.objects.count() == 0


def test_shipped_csv_is_header_only(capsys):
    call_command("load_municipalities", "data/municipios.csv")
    assert "LEIA-ME" in capsys.readouterr().out
    assert Municipality.objects.count() == 0


def test_bad_header_and_missing_file(tmp_path):
    with pytest.raises(CommandError):
        call_command("load_municipalities", write(tmp_path, "provincia;nome\n"))
    with pytest.raises(CommandError):
        call_command("load_municipalities", str(tmp_path / "nao-existe.csv"))
