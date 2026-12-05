from apps.core.domain.enums import LabeledEnum


class PaymentStatus(LabeledEnum):
    PENDING = "pending", "Pendente"
    PAID = "paid", "Pago"
    FAILED = "failed", "Falhado"
    REFUNDED = "refunded", "Reembolsado"
