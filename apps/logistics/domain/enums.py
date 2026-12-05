from apps.core.domain.enums import LabeledEnum


class FreightStatus(LabeledEnum):
    OPEN = "open", "À espera de transportador"
    ASSIGNED = "assigned", "Transportador escolhido"
    CANCELLED = "cancelled", "Cancelado"


class ProposalStatus(LabeledEnum):
    PENDING = "pending", "Pendente"
    ACCEPTED = "accepted", "Aceite"
    DECLINED = "declined", "Recusada"
