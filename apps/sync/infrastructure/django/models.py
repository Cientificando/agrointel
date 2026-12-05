import os

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models

from apps.core.infrastructure.django.models import TimeStampedModel
from apps.sync.domain.enums import ExportStatus, SyncAction, SyncStatus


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


class PrivateStorage(FileSystemStorage):
    """Armazenamento privado (fora de MEDIA_ROOT): só se descarrega por URL assinada.

    A localização é lida dos settings em cada acesso (PRIVATE_STORAGE_ROOT).
    """

    @property  # type: ignore[override]
    def base_location(self):
        return settings.PRIVATE_STORAGE_ROOT

    @property  # type: ignore[override]
    def location(self):
        return os.path.abspath(self.base_location)


def private_storage() -> PrivateStorage:
    return PrivateStorage()


class DataExport(TimeStampedModel):
    """Exportação dos próprios dados (PRD-01.7, AG-05 §6)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="data_exports")
    status = models.CharField(
        "estado", max_length=8, choices=ExportStatus.choices(), default=ExportStatus.PENDING.value
    )
    file = models.FileField("ficheiro", storage=private_storage, upload_to="exports/", blank=True)
    ready_at = models.DateTimeField("pronta em", null=True, blank=True)
    expires_at = models.DateTimeField("expira em", null=True, blank=True)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "exportação de dados"
        verbose_name_plural = "exportações de dados"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=ExportStatus.values()), name="data_export_status_valid"
            )
        ]

    @property
    def owner_id(self):
        return self.user_id
