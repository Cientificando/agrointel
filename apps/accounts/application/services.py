"""Casos de uso de identidade."""

import hashlib
import hmac
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.accounts.domain import rules
from apps.accounts.domain.rules import ensure_self_service, normalize_phone
from apps.accounts.infrastructure.django.models import Consent, PhoneOTP, User
from apps.core.domain.errors import DomainError
from apps.messaging.application.services import send_direct_sms
from apps.messaging.domain.templates import render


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


# ---------- PRD-01.4 · OTP ----------


def _otp_hash(user_id, code: str) -> str:
    key = settings.SECRET_KEY.encode()
    return hmac.new(key, f"{user_id}:{code}".encode(), hashlib.sha256).hexdigest()


@transaction.atomic
def request_otp(user: User) -> PhoneOTP:
    """Gera um código de 6 dígitos, válido 10 min, e envia-o por SMS (com limite de pedidos)."""
    now = timezone.now()
    window = now - timedelta(seconds=rules.OTP_REQUEST_WINDOW_SECONDS)
    rules.ensure_can_request_otp(PhoneOTP.objects.filter(user=user, created_at__gte=window).count())
    PhoneOTP.objects.filter(user=user, consumed_at__isnull=True).update(consumed_at=now)  # invalida os anteriores
    code = f"{secrets.randbelow(10**rules.OTP_LENGTH):0{rules.OTP_LENGTH}d}"
    otp = PhoneOTP.objects.create(
        user=user, code_hash=_otp_hash(user.pk, code), expires_at=now + timedelta(seconds=rules.OTP_TTL_SECONDS)
    )
    send_direct_sms(to=user.phone, text=render("otp", {"code": code}))
    return otp


def verify_otp(user: User, code: str) -> User:
    with transaction.atomic():
        otp = (
            PhoneOTP.objects.select_for_update()
            .filter(user=user, consumed_at__isnull=True)
            .order_by("-created_at")
            .first()
        )
        if otp is None:
            raise DomainError("Não há nenhum código ativo. Peça um novo código.", "otp_missing")
        rules.ensure_otp_usable(expired=otp.expires_at <= timezone.now(), attempts=otp.attempts)
        if not hmac.compare_digest(otp.code_hash, _otp_hash(user.pk, code)):
            otp.attempts += 1
            otp.save(update_fields=["attempts", "updated_at"])
            wrong = True
        else:
            otp.consumed_at = timezone.now()
            otp.save(update_fields=["consumed_at", "updated_at"])
            if user.phone_verified_at is None:
                user.phone_verified_at = otp.consumed_at
                user.save(update_fields=["phone_verified_at"])
            wrong = False
    if wrong:  # fora do atomic para a tentativa falhada ficar registada
        raise DomainError("Código incorreto.", "otp_invalid")
    return user


def has_active_buyer_consent(user_id) -> bool:
    """PRD-10.2: consentimento de rastreabilidade para comprador (âmbito `buyer`) ativo."""
    return Consent.objects.filter(user_id=user_id, scope="buyer", revoked_at__isnull=True).exists()
