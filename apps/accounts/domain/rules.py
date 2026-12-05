"""Regras de identidade (AG-05 §4, ADR-009)."""

import re

from apps.core.domain.errors import DomainError, RateLimited

from .enums import AccountType

ANGOLA_MOBILE = re.compile(r"^\+2449\d{8}$")

# PRD-01.2: tipos técnicos são criados e verificados pela equipa.
SELF_SERVICE_TYPES = frozenset(
    {
        AccountType.FARMER,
        AccountType.BUYER,
        AccountType.SUPPLIER,
        AccountType.COOPERATIVE,
        AccountType.TRANSPORTER,
    }
)

FARMER_TYPES = frozenset({AccountType.FARMER, AccountType.COOPERATIVE})


def normalize_phone(raw: str) -> str:
    """Aceita 9XXXXXXXX, 2449XXXXXXXX ou +2449XXXXXXXX e devolve +2449XXXXXXXX."""
    digits = re.sub(r"[\s\-()]", "", raw or "")
    if digits.startswith("00"):
        digits = "+" + digits[2:]
    if re.fullmatch(r"9\d{8}", digits):
        digits = "+244" + digits
    elif re.fullmatch(r"2449\d{8}", digits):
        digits = "+" + digits
    if not ANGOLA_MOBILE.match(digits):
        raise DomainError("Número inválido. Use um telemóvel angolano: +2449XXXXXXXX.", "invalid_phone")
    return digits


def ensure_self_service(account_type: str) -> None:
    if account_type not in SELF_SERVICE_TYPES:
        raise DomainError("Este tipo de conta requer verificação da equipa.", "account_type_restricted")


# PRD-01.4 · OTP por SMS
OTP_LENGTH = 6
OTP_TTL_SECONDS = 10 * 60
OTP_MAX_ATTEMPTS = 5
OTP_MAX_REQUESTS = 3
OTP_REQUEST_WINDOW_SECONDS = 15 * 60


def ensure_can_request_otp(recent_requests: int) -> None:
    if recent_requests >= OTP_MAX_REQUESTS:
        raise RateLimited("Pediu demasiados códigos. Aguarde alguns minutos e tente de novo.", "otp_rate_limited")


def ensure_otp_usable(*, expired: bool, attempts: int) -> None:
    if attempts >= OTP_MAX_ATTEMPTS:
        raise DomainError("Tentativas esgotadas. Peça um novo código.", "otp_attempts_exceeded")
    if expired:
        raise DomainError("O código expirou. Peça um novo código.", "otp_expired")
