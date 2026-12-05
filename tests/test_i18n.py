import re
import shutil
from pathlib import Path

import pytest
from django.conf import settings
from django.core.management import call_command
from django.utils.translation import get_language_info

from apps.core.application.i18n_audit import audit, untranslated
from apps.core.management.commands.makemessages import Command as MakeMessages

LOCALE = Path(settings.BASE_DIR) / "locale"
PT_PO = LOCALE / "pt_PT" / "LC_MESSAGES" / "django.po"


def test_templates_have_no_text_outside_gettext_prd_08_8():
    assert audit(Path(settings.BASE_DIR) / "templates") == {}


def test_audit_detects_untranslated_text():
    html = (
        '<p>{% translate "Olá" %}</p><b>Texto solto</b>{# nota #}<span>{{ x }} kg</span>'
        "{% blocktranslate %}Ok{% endblocktranslate %}"
    )
    assert untranslated(html) == ["Texto", "solto"]


def test_languages_prepared_prd_08_8():
    assert [code for code, _ in settings.LANGUAGES] == ["pt-pt", "umb", "kmb", "kg"]
    assert get_language_info("umb")["name_local"] == "Umbundu"


@pytest.mark.parametrize("lang", ["umb", "kmb", "kg"])
def test_national_language_files_are_empty_prd_08_8(lang):
    """AG-04 §2: sem tradução automática — só o cabeçalho, nenhuma cadeia traduzida."""
    text = (LOCALE / lang / "LC_MESSAGES" / "django.po").read_text(encoding="utf-8")
    msgstrs = re.findall(r'^msgstr "(.*)"$', text, flags=re.M)
    assert msgstrs == [""]
    assert f'"Language: {lang}' + chr(92) + 'n"' in text


def test_makemessages_extracts_domain_messages():
    assert "--keyword=DomainError" in MakeMessages.xgettext_options
    assert "--keyword=RateLimited" in MakeMessages.xgettext_options


@pytest.mark.skipif(
    shutil.which("xgettext") is None or not PT_PO.exists(),
    reason="Precisa do GNU gettext e do locale/pt_PT gerado com makemessages (ver docs/PROGRESS.md).",
)
def test_makemessages_finds_no_new_strings_prd_08_8(tmp_path):
    def msgids(path: Path) -> set[str]:
        return set(re.findall(r'^msgid "(.+)"$', path.read_text(encoding="utf-8"), flags=re.M))

    before = msgids(PT_PO)
    backup = tmp_path / "django.po"
    shutil.copy(PT_PO, backup)
    try:
        call_command("makemessages", "-l", "pt_PT", verbosity=0)
        assert msgids(PT_PO) - before == set()
    finally:
        shutil.copy(backup, PT_PO)
