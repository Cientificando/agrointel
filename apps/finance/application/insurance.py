"""Seguro paramétrico de clima (F3.3, PRD-20.1)."""

import logging
from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.climate.infrastructure.weather import get_rainfall_history
from apps.core.domain.errors import DomainError
from apps.finance.domain import insurance as rules
from apps.finance.domain.enums import ClaimStatus, PolicyStatus
from apps.finance.infrastructure.django.models import (
    AccessLog,
    InsuranceClaim,
    InsurancePolicy,
    InsuranceProduct,
    PartnerApiKey,
)

logger = logging.getLogger(__name__)


def terms(product: InsuranceProduct) -> rules.ProductTerms:
    return rules.ProductTerms(
        window_days=product.window_days,
        expected_rain_mm=product.expected_rain_mm,
        deficit_trigger_pct=product.deficit_trigger_pct,
        payout_pct=product.payout_pct,
        premium_rate_pct=product.premium_rate_pct,
    )


def create_product(*, key: PartnerApiKey, **data) -> InsuranceProduct:
    product = InsuranceProduct(partner_id=key.organization_id, **data)
    rules.validate_terms(terms(product))
    product.save()
    return product


def quote(product: InsuranceProduct, insured_amount_kz: Decimal) -> dict:
    return {
        "premium_kz": rules.premium(terms(product), insured_amount_kz),
        "trigger_threshold_mm": rules.trigger_threshold_mm(terms(product)),
    }


def buy_policy(*, farmer, product: InsuranceProduct, farm, insured_amount_kz: Decimal, start_date: date):
    if farm.owner_id != farmer.id:
        raise DomainError("Exploração inválida.", "not_owner")
    if farm.latitude is None or farm.longitude is None:
        raise DomainError("Adicione a localização da exploração para segurar contra a seca.", "farm_without_location")
    if not product.is_active:
        raise DomainError("Este seguro não está disponível.", "product_inactive")
    return InsurancePolicy.objects.create(
        farmer=farmer,
        product=product,
        farm=farm,
        insured_amount_kz=insured_amount_kz,
        premium_kz=rules.premium(terms(product), insured_amount_kz),
        start_date=start_date,
        end_date=start_date + timedelta(days=product.window_days - 1),
    )


def check_policies(today: date | None = None, history=None) -> int:
    """Verifica as apólices cuja janela terminou (idempotente). Devolve quantos pedidos foram criados."""
    today = today or timezone.localdate()
    history = history or get_rainfall_history()
    created = 0
    due = InsurancePolicy.objects.filter(status=PolicyStatus.ACTIVE.value, end_date__lt=today).select_related(
        "product", "farm"
    )
    for policy in due:
        lat, lon = policy.farm.latitude, policy.farm.longitude
        if lat is None or lon is None:  # coordenadas removidas depois da compra
            continue
        try:
            series = history.rainfall(float(lat), float(lon), policy.start_date, policy.end_date)
        except Exception:
            logger.warning("Chuva observada indisponível para a apólice %s.", policy.pk, exc_info=True)
            continue
        observed = sum((Decimal(str(mm)) for _, mm in series), Decimal("0"))
        result = rules.evaluate(terms(policy.product), observed, policy.insured_amount_kz)
        with transaction.atomic():
            if result is None:
                policy.status = PolicyStatus.EXPIRED.value
            else:
                policy.status = PolicyStatus.TRIGGERED.value
                _, new = InsuranceClaim.objects.get_or_create(
                    policy=policy, defaults={"data": result, "payout_kz": Decimal(result["payout_kz"])}
                )
                created += new
            policy.save(update_fields=["status", "updated_at"])
    return created


def claims_for(key: PartnerApiKey):
    return InsuranceClaim.objects.filter(policy__product__partner_id=key.organization_id).select_related(
        "policy__farmer", "policy__product"
    )


@transaction.atomic
def decide_claim(*, key: PartnerApiKey, claim_id, decision: str, reason: str) -> InsuranceClaim:
    claim = claims_for(key).select_for_update().get(pk=claim_id)
    if claim.status != ClaimStatus.PENDING:
        raise DomainError("Este pedido já foi decidido.", "claim_not_pending")
    if decision not in (ClaimStatus.APPROVED, ClaimStatus.REJECTED) or not reason.strip():
        raise DomainError("Indique a decisão e o motivo.", "invalid_decision")
    claim.status, claim.decision_reason, claim.decided_at = decision, reason.strip()[:500], timezone.now()
    claim.save()
    AccessLog.objects.create(
        organization_id=key.organization_id,
        api_key=key,
        farmer=claim.policy.farmer,
        resource="insurance_claim",
        allowed=True,
    )
    return claim
