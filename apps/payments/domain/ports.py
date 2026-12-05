"""Porta de pagamentos (ADR-015)."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol, runtime_checkable


class NotConfigured(Exception):
    """O fornecedor ainda não está configurado (falta documentação oficial e credenciais)."""


class InvalidSignature(Exception):
    """O webhook não tem uma assinatura válida."""


@dataclass(frozen=True)
class Charge:
    reference: str
    instructions: str = ""


@dataclass(frozen=True)
class WebhookEvent:
    event_id: str
    reference: str
    status: str  # "paid" ou "failed"
    amount_kz: Decimal


@runtime_checkable
class PaymentProvider(Protocol):
    name: str

    def start(self, *, intent_id: str, amount_kz: Decimal, payer_phone: str) -> Charge: ...

    def parse_webhook(self, body: bytes, headers: dict[str, str]) -> WebhookEvent: ...
