from django.conf import settings
from django.db import models

from apps.core.infrastructure.django.models import TimeStampedModel
from apps.sync.domain.enums import SyncAction, SyncStatus


class SyncOperation(TimeStampedModel):
    """Operação já processada, para o push ser idempotente (PRD-15.1)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    op_id = models.UUIDField("ID da operação (cliente)")
    entity = models.CharField("entidade", max_length=16)
    record_id = models.UUIDField("registo")
    action = models.CharField("ação", max_length=8, choices=SyncAction.choices())
    status = models.CharField("resultado", max_length=8, choices=SyncStatus.choices())
    result = models.JSONField("resposta", default=dict)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "operação de sincronização"
        verbose_name_plural = "operações de sincronização"
        constraints = [
            models.UniqueConstraint(fields=["user", "op_id"], name="sync_op_unique_per_user"),
            models.CheckConstraint(condition=models.Q(action__in=SyncAction.values()), name="sync_op_action_valid"),
            models.CheckConstraint(condition=models.Q(status__in=SyncStatus.values()), name="sync_op_status_valid"),
        ]
