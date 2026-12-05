"""Despachante de eventos de domínio (AG-01 §4, ADR-012, PRD-08.7).

`publish` regista a entrega em `transaction.on_commit`: os subscritores só são
chamados depois do commit; num rollback nunca são chamados. A falha de um
subscritor é registada e não impede os restantes.
"""

import logging
from collections import defaultdict
from collections.abc import Callable
from functools import partial
from typing import Any

from django.db import transaction

from apps.core.domain.events import DomainEvent

logger = logging.getLogger(__name__)

Handler = Callable[[Any], object]  # o valor devolvido é ignorado
_subscribers: dict[type[DomainEvent], list[Handler]] = defaultdict(list)


def subscribe(event_type: type[DomainEvent], handler: Handler) -> None:
    """Idempotente: o mesmo subscritor não é registado duas vezes."""
    if handler not in _subscribers[event_type]:
        _subscribers[event_type].append(handler)


def unsubscribe(event_type: type[DomainEvent], handler: Handler) -> None:
    if handler in _subscribers[event_type]:
        _subscribers[event_type].remove(handler)


def publish(event: DomainEvent) -> None:
    transaction.on_commit(partial(_dispatch, event))


def _dispatch(event: DomainEvent) -> None:
    for handler in list(_subscribers[type(event)]):
        try:
            handler(event)
        except Exception:
            logger.exception("Subscritor %s falhou no evento %s", getattr(handler, "__name__", handler), event.name)
