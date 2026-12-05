from apps.core.domain.enums import LabeledEnum


class PartnerScope(LabeledEnum):
    CREDIT_SCORE = "credit_score", "Ler score agrícola"
    CREDIT = "credit", "Pedidos de crédito"
    INSURANCE = "insurance", "Seguros"
