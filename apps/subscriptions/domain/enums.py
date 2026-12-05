from apps.core.domain.enums import LabeledEnum


class SubscriptionStatus(LabeledEnum):
    PENDING = "pending", "À espera de pagamento"
    ACTIVE = "active", "Ativa"
    EXPIRED = "expired", "Expirada"
    CANCELLED = "cancelled", "Cancelada"


class Feature(LabeledEnum):
    COOPERATIVE_DASHBOARD = "cooperative_dashboard", "Painel da cooperativa"
    BUYER_DASHBOARD = "buyer_dashboard", "Painel do comprador"
