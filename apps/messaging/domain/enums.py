from apps.core.domain.enums import LabeledEnum


class Channel(LabeledEnum):
    IN_APP = "in_app", "Na aplicação"
    WHATSAPP = "whatsapp", "WhatsApp"
    SMS = "sms", "SMS"


class NotificationStatus(LabeledEnum):
    PENDING = "pending", "Pendente"
    SENT = "sent", "Enviada"
    FAILED = "failed", "Falhada"
