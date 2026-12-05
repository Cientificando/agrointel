from apps.core.domain.enums import LabeledEnum


class ListingKind(LabeledEnum):
    PRODUCT = "product", "Produto agrícola (venda)"
    INPUT = "input", "Insumo (venda)"
    DEMAND = "demand", "Procura (compra)"


class ListingStatus(LabeledEnum):
    ACTIVE = "active", "Ativo"
    CLOSED = "closed", "Fechado"


class OfferStatus(LabeledEnum):
    PENDING = "pending", "Pendente"
    ACCEPTED = "accepted", "Aceite"
    DECLINED = "declined", "Recusada"
    WITHDRAWN = "withdrawn", "Retirada"


class OrderStatus(LabeledEnum):
    CONFIRMED = "confirmed", "Confirmada"
    IN_TRANSIT = "in_transit", "Em transporte"
    DELIVERED = "delivered", "Entregue"
    CANCELLED = "cancelled", "Cancelada"


class Unit(LabeledEnum):
    KG = "kg", "kg"
    TON = "t", "tonelada"
    SACK_50 = "sack50", "saco de 50 kg"
    BOX = "box", "caixa"
    LITER = "l", "litro"
    UNIT = "un", "unidade"


class InputRequestStatus(LabeledEnum):
    OPEN = "open", "Aberto"
    AGGREGATED = "aggregated", "Agregado num anúncio"
    CANCELLED = "cancelled", "Cancelado"
