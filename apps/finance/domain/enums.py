from apps.core.domain.enums import LabeledEnum


class PartnerScope(LabeledEnum):
    CREDIT_SCORE = "credit_score", "Ler score agrícola"
    CREDIT = "credit", "Pedidos de crédito"
    INSURANCE = "insurance", "Seguros"


class LoanStatus(LabeledEnum):
    SUBMITTED = "submitted", "Enviado ao parceiro"
    APPROVED = "approved", "Aprovado pelo parceiro"
    DECLINED = "declined", "Recusado pelo parceiro"
    WITHDRAWN = "withdrawn", "Retirado pelo produtor"


class PolicyStatus(LabeledEnum):
    ACTIVE = "active", "Ativa"
    TRIGGERED = "triggered", "Gatilho atingido"
    EXPIRED = "expired", "Terminada sem gatilho"


class ClaimStatus(LabeledEnum):
    PENDING = "pending", "À espera do parceiro"
    APPROVED = "approved", "Aprovado pelo parceiro"
    REJECTED = "rejected", "Recusado pelo parceiro"
