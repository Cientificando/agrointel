from decimal import Decimal

from apps.core.domain.errors import DomainError


def ensure_subscribable(*, price_kz: Decimal, is_active: bool, has_active: bool) -> None:
    if not is_active:
        raise DomainError("Este plano não está disponível.", "plan_inactive")
    if price_kz <= 0:
        raise DomainError("O preço deste plano ainda não foi definido.", "plan_price_undefined")
    if has_active:
        raise DomainError("Já tem uma subscrição ativa deste plano.", "already_subscribed")
