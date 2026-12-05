"""Pedidos de crédito (PRD-19.5). A decisão é sempre da instituição parceira (AG-00 §6)."""

from decimal import Decimal

from apps.core.domain.errors import DomainError

from .enums import LoanStatus

DECISIONS = frozenset({LoanStatus.APPROVED, LoanStatus.DECLINED})


def ensure_valid_application(*, amount_kz: Decimal, partner_kind: str) -> None:
    if amount_kz is None or amount_kz <= 0:
        raise DomainError("O valor pedido tem de ser maior que zero.", "invalid_amount")
    if partner_kind != "financial":
        raise DomainError("Os pedidos de crédito só podem ser enviados a instituições financeiras.", "not_financial")


def ensure_decidable(*, status: str, decision: str, reason: str) -> None:
    if status != LoanStatus.SUBMITTED:
        raise DomainError("Este pedido já não está à espera de decisão.", "loan_not_pending")
    if decision not in DECISIONS:
        raise DomainError("A decisão tem de ser aprovado ou recusado.", "invalid_decision")
    if not reason.strip():
        raise DomainError("Indique o motivo da decisão.", "missing_reason")


def ensure_withdrawable(status: str) -> None:
    if status != LoanStatus.SUBMITTED:
        raise DomainError("Só pode retirar um pedido que ainda não foi decidido.", "loan_not_pending")
