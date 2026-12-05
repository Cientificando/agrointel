from dataclasses import dataclass

from apps.core.domain.events import DomainEvent


@dataclass(frozen=True)
class PaymentConfirmed(DomainEvent):
    intent_id: str
    payer_id: str
