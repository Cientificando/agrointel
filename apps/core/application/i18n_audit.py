"""Auditoria de cadeias fora de gettext nos templates (F3.7, PRD-08.8).

Remove comentários, blocos `translate`/`blocktranslate`, outras etiquetas e variáveis do Django, `script`/`style`
e etiquetas HTML; o que sobra é texto visível que não passa por gettext.
"""

import re
from pathlib import Path

# Símbolos e unidades que não se traduzem (marca, moeda e unidades do SI/AG-01 §5).
ALLOWED = frozenset({"AgroIntel", "Kz", "kg", "ha", "Kz/kg", "Kz/ha", "kg/ha", "API", "CSV", "QR", "★", "ℹ"})

_PATTERNS = [
    re.compile(r"\{#.*?#\}", re.S),
    re.compile(r"\{%\s*comment\s*%\}.*?\{%\s*endcomment\s*%\}", re.S),
    re.compile(r"\{%\s*blocktranslate.*?%\}.*?\{%\s*endblocktranslate\s*%\}", re.S),
    re.compile(r"\{%.*?%\}", re.S),
    re.compile(r"\{\{.*?\}\}", re.S),
    re.compile(r"<script\b.*?</script>", re.S | re.I),
    re.compile(r"<style\b.*?</style>", re.S | re.I),
    re.compile(r"<[^>]+>", re.S),
    re.compile(r"&[a-zA-Z#0-9]+;"),
]


def untranslated(text: str) -> list[str]:
    for pattern in _PATTERNS:
        text = pattern.sub(" ", text)
    words = [w.strip(".,:;·()[]←→—–-!?/\"'*+|") for w in text.split()]
    return [w for w in words if w and any(c.isalpha() for c in w) and w not in ALLOWED]


def audit(template_dir: Path) -> dict[str, list[str]]:
    found = {}
    for path in sorted(template_dir.rglob("*.html")):
        words = untranslated(path.read_text(encoding="utf-8"))
        if words:
            found[str(path.relative_to(template_dir))] = words
    return found
