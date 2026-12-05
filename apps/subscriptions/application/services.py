"""Planos e subscrições (F2.4, PRD-11)."""

from datetime import timedelta
from uuid import UUID

from django.db import transaction
from django.utils import timezone

from apps.payments.application.services import create_intent
from apps.payments.domain.events import PaymentConfirmed
from apps.subscriptions.domain import rules
from apps.subscriptions.domain.enums import SubscriptionStatus
from apps.subscriptions.infrastructure.django.models import Plan, Subscription


def active_subscriptions(user):
    now = timezone.now()
    return Subscription.objects.filter(user=user, status=SubscriptionStatus.ACTIVE.value, ends_at__gt=now)


def has_entitlement(user, feature: str) -> bool:
    """PRD-11.2: a funcionalidade paga só existe com subscrição ativa de um plano que a inclua."""
    if not getattr(user, "is_authenticated", False):
        return False
    return active_subscriptions(user).filter(plan__entitlements__feature=feature).exists()


@transaction.atomic
def subscribe(*, user, plan: Plan, idempotency_key: str) -> Subscription:
    """PRD-11.1: cria a subscrição pendente e o pagamento pela porta de pagamentos."""
    existing = Subscription.objects.filter(user=user, payment__idempotency_key=idempotency_key).first()
    if existing is not None:
        return existing
    rules.ensure_subscribable(
        price_kz=plan.price_kz,
        is_active=plan.is_active,
        has_active=active_subscriptions(user).filter(plan=plan).exists(),
    )
    intent = create_intent(payer=user, amount_kz=plan.price_kz, idempotency_key=idempotency_key)
    return Subscription.objects.create(user=user, plan=plan, payment=intent)


def on_payment_confirmed(event: PaymentConfirmed) -> None:
    subscription = Subscription.objects.select_related("plan").filter(payment_id=UUID(event.intent_id)).first()
    if subscription is None or subscription.status != SubscriptionStatus.PENDING:
        return
    now = timezone.now()
    subscription.status = SubscriptionStatus.ACTIVE.value
    subscription.starts_at, subscription.ends_at = now, now + timedelta(days=subscription.plan.period_days)
    subscription.save(update_fields=["status", "starts_at", "ends_at", "updated_at"])
