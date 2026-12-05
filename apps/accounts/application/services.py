"""Casos de uso de identidade."""

from django.db import transaction
from django.utils import timezone

from apps.accounts.domain.rules import ensure_self_service, normalize_phone
from apps.accounts.infrastructure.django.models import Consent, User
from apps.core.domain.errors import DomainError


@transaction.atomic
def register_user(*, phone: str, password: str, full_name: str, account_type: str, **extra) -> User:
    """PRD-01.1 / PRD-01.2."""
    ensure_self_service(account_type)
    phone = normalize_phone(phone)
    if User.objects.filter(phone=phone).exists():
        raise DomainError("Já existe uma conta com este telefone.", "phone_taken")
    return User.objects.create_user(
        phone=phone, password=password, full_name=full_name, account_type=account_type, **extra
    )


def revoke_consent(consent: Consent) -> Consent:
    """PRD-01.6: revogação imediata e idempotente."""
    if consent.revoked_at is None:
        consent.revoked_at = timezone.now()
        consent.save(update_fields=["revoked_at", "updated_at"])
    return consent


def has_active_consent(*, user_id, scope: str, organization_id) -> bool:
    """Verificado em cada leitura de um parceiro (AG-05 §3)."""
    return Consent.objects.filter(
        user_id=user_id, scope=scope, granted_to_id=organization_id, revoked_at__isnull=True
    ).exists()
