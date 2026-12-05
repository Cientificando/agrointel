"""Chaves de API de parceiros: só se guarda o hash (CLAUDE.md §12)."""

import hashlib
import secrets

PREFIX_LENGTH = 8


def new_key() -> tuple[str, str, str]:
    """Devolve (chave completa para mostrar uma vez, prefixo, hash)."""
    prefix = secrets.token_hex(PREFIX_LENGTH // 2)
    key = f"agk_{prefix}_{secrets.token_urlsafe(32)}"
    return key, prefix, hash_key(key)


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def prefix_of(key: str) -> str | None:
    parts = key.split("_", 2)  # o segredo pode conter "_"
    return parts[1] if len(parts) == 3 and parts[0] == "agk" else None
