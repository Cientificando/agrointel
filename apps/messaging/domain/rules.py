"""Regras de entrega de notificações (PRD-14.2)."""

MAX_ATTEMPTS = 5
BASE_DELAY_SECONDS = 60


def retry_delay(attempt: int) -> int:
    """Espera exponencial depois da tentativa `attempt` (1 → 60 s, 2 → 120 s, 3 → 240 s…)."""
    return BASE_DELAY_SECONDS * 2 ** max(attempt - 1, 0)


def should_retry(attempts: int) -> bool:
    return attempts < MAX_ATTEMPTS
