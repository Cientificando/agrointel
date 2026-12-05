"""Casos de uso do território (PRD-02.4)."""

import csv
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from django.db import transaction

from apps.core.domain.errors import DomainError
from apps.geo.infrastructure.django.models import Municipality, Province


@dataclass
class LoadReport:
    created: int = 0
    existing: int = 0
    errors: list[str] = field(default_factory=list)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None or {"province_code", "name"} - set(reader.fieldnames):
            raise DomainError("O CSV tem de ter as colunas province_code,name.", "invalid_csv")
        return list(reader)


@transaction.atomic
def load_municipalities(rows: Iterable[dict[str, str]]) -> LoadReport:
    """Idempotente. Uma província desconhecida aborta tudo (nada é carregado)."""
    provinces = {p.code: p for p in Province.objects.all()}
    report = LoadReport()
    valid: list[tuple[Province, str]] = []
    for line, row in enumerate(rows, start=2):
        code, name = (row.get("province_code") or "").strip(), " ".join((row.get("name") or "").split())
        if not code and not name:
            continue
        if code not in provinces:
            report.errors.append(f"Linha {line}: província desconhecida '{code}'.")
        elif not name:
            report.errors.append(f"Linha {line}: nome do município em falta.")
        else:
            valid.append((provinces[code], name))
    if report.errors:
        raise DomainError(" ".join(report.errors), "invalid_municipalities")
    for province, name in valid:
        _, created = Municipality.objects.get_or_create(province=province, name=name)
        if created:
            report.created += 1
        else:
            report.existing += 1
    return report
