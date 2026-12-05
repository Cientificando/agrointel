"""Feature flags das fases F2 e F3 (ADR-011). Todas desligadas por omissão."""

ORDERS_FULL = "orders_full"
PAYMENTS = "payments"
TRACEABILITY = "traceability"
SUBSCRIPTIONS = "subscriptions"
DASHBOARDS = "dashboards"
CREDIT_SCORE = "credit_score"
CREDIT = "credit"
INSURANCE = "insurance"
LOGISTICS = "logistics"
GROUP_BUYING = "group_buying"
USSD = "ussd"

DESCRIPTIONS: dict[str, str] = {
    ORDERS_FULL: "F2 · Encomendas completas (transporte, entrega, cancelamento) e reputação",
    PAYMENTS: "F2 · Pagamentos por Multicaixa Express",
    TRACEABILITY: "F2 · Rastreabilidade de lotes com página pública e QR code",
    SUBSCRIPTIONS: "F2 · Planos Pro e Business",
    DASHBOARDS: "F2 · Painéis de cooperativa, comprador e institucional",
    CREDIT_SCORE: "F3 · Score agrícola e API de parceiros",
    CREDIT: "F3 · Pedidos de crédito a parceiros",
    INSURANCE: "F3 · Seguro paramétrico de clima",
    LOGISTICS: "F3 · Pedidos de frete e agrupamento por rota",
    GROUP_BUYING: "F3 · Compras agregadas de insumos",
    USSD: "F3 · Canal USSD",
}
