"""Motor de sincronização (AG-02 §3, PRD-03.8, PRD-15).

O motor não conhece as entidades: recebe um registo de `EntityHandler` da camada de
interface, que valida o formato e delega nos serviços de cada contexto (as regras de
domínio aplicam-se como na API normal).
"""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from django.db import IntegrityError, transaction
from django.db.models import Model, Q

from apps.core.domain.errors import DomainError
from apps.sync.domain import rules
from apps.sync.domain.enums import SyncAction, SyncStatus
from apps.sync.infrastructure.django.models import SyncOperation

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EntityHandler:
    name: str
    model: Any
    owner_lookup: str
    dump: Callable[[Model], dict]
    upsert: Callable[[Any, Model | None, str, dict], Model] | None = None


def push(*, user, operations: list[dict], handlers: dict[str, EntityHandler]) -> list[dict]:
    if len(operations) > rules.MAX_PUSH_OPERATIONS:
        raise DomainError(f"Máximo de {rules.MAX_PUSH_OPERATIONS} operações por envio.", "batch_too_large")
    return [_apply(user, op, handlers) for op in operations]


def _apply(user, op: dict, handlers: dict[str, EntityHandler]) -> dict:
    stored = SyncOperation.objects.filter(user=user, op_id=op["op_id"]).first()
    if stored is not None:
        return {**stored.result, "replayed": True}
    base = {"op_id": str(op["op_id"]), "entity": op["entity"], "id": str(op["id"])}
    try:
        with transaction.atomic():
            outcome = _execute(user, op, handlers.get(op["entity"]))
    except DomainError as exc:
        outcome = {"status": SyncStatus.ERROR.value, "code": exc.code, "detail": exc.message}
    except Exception:
        logger.exception("Falha inesperada na operação de sincronização %s", op["op_id"])
        outcome = {"status": SyncStatus.ERROR.value, "code": "server_error", "detail": "Erro inesperado no servidor."}
    result = {**base, **outcome}
    try:
        with transaction.atomic():
            SyncOperation.objects.create(
                user=user,
                op_id=op["op_id"],
                entity=op["entity"],
                record_id=op["id"],
                action=op["action"],
                status=result["status"],
                result=result,
            )
    except IntegrityError:  # o mesmo op_id chegou em paralelo: devolve o que ficou guardado
        stored = SyncOperation.objects.get(user=user, op_id=op["op_id"])
        return {**stored.result, "replayed": True}
    return result


def _execute(user, op: dict, handler: EntityHandler | None) -> dict:
    if handler is None or handler.upsert is None:
        raise DomainError("Esta entidade não pode ser enviada pelo cliente.", "entity_not_syncable")
    record_id, client_ts = str(op["id"]), op["updated_at"]
    obj = handler.model.all_objects.select_for_update().filter(pk=record_id).first()
    if obj is not None and not handler.model.all_objects.filter(pk=record_id, **{handler.owner_lookup: user}).exists():
        raise DomainError("Registo não encontrado.", "not_found")  # PRD-15.3: não revela registos alheios
    if obj is not None and not rules.should_apply(client_ts, obj.updated_at):
        return {"status": SyncStatus.STALE.value, "server": _change(handler, obj)}
    if op["action"] == SyncAction.DELETE:
        if obj is not None and obj.deleted_at is None:
            obj.soft_delete()
        return {"status": SyncStatus.APPLIED.value}
    if obj is not None and obj.deleted_at is not None:
        raise DomainError("O registo foi eliminado.", "record_deleted")
    saved: Any = handler.upsert(user, obj, record_id, op.get("data") or {})
    saved.refresh_from_db()
    return {"status": SyncStatus.APPLIED.value, "server_updated_at": saved.updated_at.isoformat()}


def _change(handler: EntityHandler, obj) -> dict:
    return {
        "entity": handler.name,
        "id": str(obj.pk),
        "updated_at": obj.updated_at.isoformat(),
        "deleted": obj.deleted_at is not None,
        "data": handler.dump(obj),
    }


def pull(*, user, cursor: str | None, limit: int, handlers: dict[str, EntityHandler]) -> dict:
    """Alterações do próprio utilizador desde o cursor, ordenadas por (updated_at, entidade, id)."""
    limit = max(1, min(limit, rules.MAX_PULL_LIMIT))
    since: tuple[datetime, str, str] | None = rules.decode_cursor(cursor) if cursor else None
    rows: list[tuple[datetime, str, str, Any, EntityHandler]] = []
    for name, handler in handlers.items():
        qs = handler.model.all_objects.filter(**{handler.owner_lookup: user})
        if since is not None:
            stamp, entity, record_id = since
            if name > entity:
                qs = qs.filter(updated_at__gte=stamp)
            elif name == entity:
                qs = qs.filter(Q(updated_at__gt=stamp) | Q(updated_at=stamp, pk__gt=record_id))
            else:
                qs = qs.filter(updated_at__gt=stamp)
        for obj in qs.order_by("updated_at", "pk")[: limit + 1]:
            rows.append((obj.updated_at, name, obj.pk.hex, obj, handler))
    rows.sort(key=lambda r: (r[0], r[1], r[2]))
    page, has_more = rows[:limit], len(rows) > limit
    next_cursor = rules.encode_cursor(page[-1][0], page[-1][1], str(page[-1][3].pk)) if page else cursor
    return {"changes": [_change(h, obj) for *_, obj, h in page], "next_cursor": next_cursor, "has_more": has_more}
