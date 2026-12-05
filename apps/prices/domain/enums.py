from apps.core.domain.enums import LabeledEnum


class PriceSource(LabeledEnum):
    AGENT = "agent", "Recolha por agente de campo"
    TRANSACTION = "transaction", "Encomenda na plataforma"
    OFFICIAL = "official", "Fonte oficial"
    PARTNER = "partner", "Parceiro"
