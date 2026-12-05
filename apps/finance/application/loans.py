"""Pedidos de crédito (F3.2, PRD-19.5)."""

from django.db import transaction
from django.utils import timezone

from apps.finance.domain import loans as rules
from apps.finance.domain.enums import LoanStatus
from apps.finance.infrastructure.django.models import AccessLog, LoanApplication, PartnerApiKey


def apply(*, farmer, partner, amount_kz, purpose: str) -> LoanApplication:
    rules.ensure_valid_application(amount_kz=amount_kz, partner_kind=partner.kind)
    return LoanApplication.objects.create(farmer=farmer, partner=partner, amount_kz=amount_kz, purpose=purpose)


def withdraw(application: LoanApplication) -> LoanApplication:
    rules.ensure_withdrawable(application.status)
    application.status = LoanStatus.WITHDRAWN.value
    application.save(update_fields=["status", "updated_at"])
    return application


def for_partner(key: PartnerApiKey):
    return LoanApplication.objects.filter(partner_id=key.organization_id).select_related("farmer")


@transaction.atomic
def decide(*, key: PartnerApiKey, application_id, decision: str, reason: str) -> LoanApplication:
    """Só a instituição destinatária decide (PRD-19.5); o acesso fica registado (PRD-19.4)."""
    application = for_partner(key).select_for_update().get(pk=application_id)
    rules.ensure_decidable(status=application.status, decision=decision, reason=reason)
    application.status, application.decision_reason = decision, reason.strip()[:500]
    application.decided_at, application.decided_by_key = timezone.now(), key
    application.save()
    AccessLog.objects.create(
        organization_id=key.organization_id,
        api_key=key,
        farmer=application.farmer,
        resource="loan_decision",
        allowed=True,
    )
    return application
