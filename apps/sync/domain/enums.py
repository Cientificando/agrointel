from apps.core.domain.enums import LabeledEnum


class SyncAction(LabeledEnum):
    UPSERT = "upsert", "Criar ou atualizar"
    DELETE = "delete", "Eliminar"


class SyncStatus(LabeledEnum):
    APPLIED = "applied", "Aplicada"
    STALE = "stale", "Ignorada (o servidor tem versão mais recente)"
    ERROR = "error", "Erro"


class ExportStatus(LabeledEnum):
    PENDING = "pending", "Em preparação"
    READY = "ready", "Pronta"
    FAILED = "failed", "Falhada"
