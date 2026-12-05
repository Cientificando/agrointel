"""Regras puras da sincronização (AG-02 §3)."""

import base64
import binascii
from datetime import datetime

from apps.core.domain.errors import DomainError

MAX_PUSH_OPERATIONS = 500
DEFAULT_PULL_LIMIT = 200
MAX_PULL_LIMIT = 500


def should_apply(client_updated_at: datetime, server_updated_at: datetime | None) -> bool:
    """PRD-15.2: vence o `updated_at` mais recente (em empate, mantém-se o servidor)."""
    return server_updated_at is None or client_updated_at > server_updated_at


def encode_cursor(updated_at: datetime, entity: str, record_id: str) -> str:
    raw = f"{updated_at.isoformat()}|{entity}|{record_id}".encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_cursor(cursor: str) -> tuple[datetime, str, str]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        stamp, entity, record_id = base64.urlsafe_b64decode(padded).decode().split("|")
        return datetime.fromisoformat(stamp), entity, record_id
    except (ValueError, binascii.Error, UnicodeDecodeError) as exc:
        raise DomainError("Cursor de sincronização inválido.", "invalid_cursor") from exc
