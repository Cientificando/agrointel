from dataclasses import dataclass

from apps.core.domain.events import DomainEvent


@dataclass(frozen=True)
class AlertRaised(DomainEvent):
    """AG-01 §4: o módulo de mensagens envia o alerta aos destinatários."""

    alert_id: str
    recipient_ids: tuple[str, ...]
    message: str
