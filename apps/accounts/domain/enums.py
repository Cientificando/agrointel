from apps.core.domain.enums import LabeledEnum


class AccountType(LabeledEnum):
    FARMER = "farmer", "Agricultor"
    BUYER = "buyer", "Empresa compradora"
    SUPPLIER = "supplier", "Fornecedor de insumos"
    COOPERATIVE = "cooperative", "Cooperativa / associação"
    TRANSPORTER = "transporter", "Transportador"
    AGENT = "agent", "Agente de campo"
    AGRONOMIST = "agronomist", "Técnico agrónomo"
    FINANCIAL = "financial", "Instituição financeira"


class MembershipRole(LabeledEnum):
    ADMIN = "admin", "Administrador"
    MEMBER = "member", "Membro"


class ConsentScope(LabeledEnum):
    CREDIT = "credit", "Avaliação de crédito"
    INSURANCE = "insurance", "Seguro"
    BUYER = "buyer", "Rastreabilidade para comprador"
    RESEARCH = "research", "Investigação (anonimizada)"


class Language(LabeledEnum):
    PT = "pt", "Português"
    UMBUNDU = "umb", "Umbundu"
    KIMBUNDU = "kmb", "Kimbundu"
    KIKONGO = "kg", "Kikongo"
