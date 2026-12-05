"""Adaptadores da porta PaymentProvider (ADR-015)."""

import hashlib
import hmac
import json
from decimal import Decimal, InvalidOperation

from django.conf import settings

from apps.payments.domain.ports import Charge, InvalidSignature, NotConfigured, PaymentProvider, WebhookEvent

FAKE_SIGNATURE_HEADER = "X-Fake-Signature"


class FakePaymentProvider:
    """Simula o fornecedor: referência determinística e webhook assinado com HMAC-SHA256."""

    name = "fake"

    def __init__(self, secret: str | None = None) -> None:
        self.secret = settings.PAYMENTS_WEBHOOK_SECRET if secret is None else secret

    def start(self, *, intent_id: str, amount_kz: Decimal, payer_phone: str) -> Charge:
        return Charge(reference=f"fake-{intent_id}", instructions="Pagamento simulado (ambiente de desenvolvimento).")

    def sign(self, body: bytes) -> str:
        return hmac.new(self.secret.encode(), body, hashlib.sha256).hexdigest()

    def signed_event(self, *, event_id: str, reference: str, status: str, amount_kz: str) -> tuple[bytes, dict]:
        """Gera um webhook como o fornecedor o enviaria (testes e simulação)."""
        body = json.dumps({"id": event_id, "reference": reference, "status": status, "amount": amount_kz}).encode()
        return body, {FAKE_SIGNATURE_HEADER: self.sign(body)}

    def parse_webhook(self, body: bytes, headers: dict[str, str]) -> WebhookEvent:
        received = headers.get(FAKE_SIGNATURE_HEADER, "")
        if not self.secret or not received or not hmac.compare_digest(self.sign(body), received):
            raise InvalidSignature("Assinatura inválida.")
        try:
            data = json.loads(body)
            return WebhookEvent(
                event_id=str(data["id"]),
                reference=str(data["reference"]),
                status=str(data["status"]),
                amount_kz=Decimal(str(data["amount"])),
            )
        except (ValueError, KeyError, TypeError, InvalidOperation) as exc:
            raise InvalidSignature("Conteúdo do webhook inválido.") from exc


class MulticaixaExpressProvider:
    """Multicaixa Express: só interface e configuração (ADR-015).

    Não se implementa o protocolo sem a documentação oficial do integrador e as credenciais.
    Configuração prevista: MCX_API_URL, MCX_MERCHANT_ID, MCX_API_KEY, MCX_WEBHOOK_SECRET.
    """

    name = "multicaixa"
    _message = (
        "Multicaixa Express ainda não está configurado: falta a documentação oficial do integrador e as credenciais."
    )

    def __init__(self) -> None:
        self.api_url = settings.MCX_API_URL
        self.merchant_id = settings.MCX_MERCHANT_ID

    def start(self, *, intent_id: str, amount_kz: Decimal, payer_phone: str) -> Charge:
        raise NotConfigured(self._message)

    def parse_webhook(self, body: bytes, headers: dict[str, str]) -> WebhookEvent:
        raise NotConfigured(self._message)


PROVIDERS: dict[str, type] = {"fake": FakePaymentProvider, "multicaixa": MulticaixaExpressProvider}


def get_payment_provider(name: str | None = None) -> PaymentProvider:
    key = name or settings.PAYMENT_PROVIDER
    if key not in PROVIDERS:
        raise NotConfigured(f"Fornecedor de pagamentos desconhecido: {key}")
    provider = PROVIDERS[key]()
    if not isinstance(provider, PaymentProvider):  # pragma: no cover - garantido pelos adaptadores acima
        raise TypeError(key)
    return provider
