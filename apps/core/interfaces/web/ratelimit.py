"""Limite simples por chave na cache (login e registo na web, CLAUDE.md §12)."""

from django.core.cache import cache


def hit(key: str, *, limit: int, window_seconds: int) -> bool:
    """Regista uma tentativa; devolve True se o limite já foi ultrapassado."""
    cache_key = f"ratelimit:{key}"
    added = cache.add(cache_key, 1, window_seconds)
    count = 1 if added else cache.incr(cache_key)
    return count > limit
