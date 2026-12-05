"""Regras dos painéis (AG-05 §2): agregados sem grupos pequenos."""

import csv
import io
from collections.abc import Iterable

MIN_GROUP_SIZE = 10


def suppress_small_groups(
    rows: list[dict], *, size_key: str = "producers", k: int = MIN_GROUP_SIZE
) -> tuple[list[dict], int]:
    """PRD-12.1: devolve só os grupos com pelo menos k produtores e quantos foram suprimidos."""
    kept = [row for row in rows if row[size_key] >= k]
    return kept, len(rows) - len(kept)


def to_csv(rows: Iterable[dict], columns: list[str]) -> str:
    """PRD-12.2: CSV com separador vírgula e cabeçalho."""
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return out.getvalue()
