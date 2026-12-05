"""Casos de uso de pagamentos (PRD-07.6, PRD-09)."""

import logging

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.core.application.events import publish
from apps.core.domain.errors import DomainError
from apps.marketplace.infrastructure.django.models import Order
from apps.payments.domain import rules
from apps.payments.domain.enums import PaymentStatus
from apps.payments.domain.events import PaymentConfirmed
from apps.payments.domain.ports import NotConfigured, PaymentProvider
from apps.payments.infrastructure.django.models import PaymentEvent, PaymentIntent
from apps.payments.infrastructure.providers import get_payment_provider

logger = logging.getLogger(__name__)


def create_intent(
    *, payer, amount_kz, idempotency_key: str, order: Order | None = None, provider: PaymentProvider | None = None
) -> PaymentIntent:
    """Cria (ou devolve, pela chave) um pagamento e inicia-o no fornecedor (PRD-09.1, PRD-11.1)."""
    existing = PaymentIntent.objects.filter(payer=payer, idempotency_key=idempotency_key).first()
    if existing is not None:
        return existing
    provider = provider or get_payment_provider()
    try:
        with transaction.atomic():
            intent = PaymentIntent.objects.create(
                payer=payer,
                order=order,
                amount_kz=rules.money(amount_kz),
                idempotency_key=idempotency_key,
                provider=provider.name,
            )
    except IntegrityError:  # pedido repetido em paralelo
        return PaymentIntent.objects.get(payer=payer, idempotency_key=idempotency_key)
    try:
        charge = provider.start(intent_id=str(intent.pk), amount_kz=intent.amount_kz, payer_phone=payer.phone)
    except NotConfigured as exc:
        raise DomainError(str(exc), "provider_not_configured") from exc
    intent.provider_reference, intent.instructions = charge.reference, charge.instructions[:255]
    intent.save(update_fields=["provider_reference", "instructions", "updated_at"])
    return intent


def pay_order(*, payer, order: Order, idempotency_key: str, provider: PaymentProvider | None = None) -> PaymentIntent:
    """PRD-09.1: a mesma chave devolve o mesmo pagamento."""
    existing = PaymentIntent.objects.filter(payer=payer, idempotency_key=idempotency_key).first()
    if existing is not None:
        return existing
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order.pk)
        rules.ensure_payable(
            is_buyer=order.buyer_id == payer.id,
            order_status=order.status,
            already_paid=order.payments.filter(status=PaymentStatus.PAID.value).exists(),
        )
        return create_intent(
            payer=payer, amount_kz=order.total_kz, idempotency_key=idempotency_key, order=order, provider=provider
        )


def handle_webhook(*, provider: PaymentProvider, body: bytes, headers: dict[str, str]) -> PaymentIntent | None:
    """PRD-09.2 e 09.3. Levanta InvalidSignature (→ 403). Idempotente por ID do evento."""
    event = provider.parse_webhook(body, headers)
    with transaction.atomic():
        intent = (
            PaymentIntent.objects.select_for_update()
            .filter(provider=provider.name, provider_reference=event.reference)
            .first()
        )
        _, created = PaymentEvent.objects.get_or_create(
            provider=provider.name,
            event_id=event.event_id,
            defaults={
                "intent": intent,
                "payload": {"reference": event.reference, "status": event.status, "amount": str(event.amount_kz)},
            },
        )
        if not created or intent is None or intent.status != PaymentStatus.PENDING:
            return intent
        intent.paid_amount_kz = rules.money(event.amount_kz)
        if event.status != "paid":
            intent.status, intent.failure_reason = PaymentStatus.FAILED.value, "provider_declined"
        elif not rules.amount_matches(intent.amount_kz, event.amount_kz):
            intent.status, intent.failure_reason = PaymentStatus.FAILED.value, "amount_mismatch"
            logger.warning("Pagamento %s com valor diferente do total.", intent.pk)
        else:
            intent.status, intent.paid_at = PaymentStatus.PAID.value, timezone.now()
            publish(PaymentConfirmed(intent_id=str(intent.pk), payer_id=str(intent.payer_id)))
        intent.save()
    return intent
