"""Navegação por perfil (AG-05 §4, AG-06 §3). Ex.: um fornecedor não vê o caderno de campo."""

from dataclasses import dataclass
from typing import Any

from django.utils.translation import gettext_lazy as _

from apps.accounts.domain.enums import AccountType

FARMER = frozenset({AccountType.FARMER.value, AccountType.COOPERATIVE.value})
MARKET = FARMER | {AccountType.BUYER.value, AccountType.SUPPLIER.value}
PUBLISHERS = MARKET
AGRONOMIST = frozenset({AccountType.AGRONOMIST.value})
EVERYONE = frozenset(AccountType.values())


@dataclass(frozen=True)
class NavItem:
    url_name: str
    label: Any  # texto traduzível (gettext_lazy)
    profiles: frozenset[str]
    section: str


NAV: tuple[NavItem, ...] = (
    NavItem("web:dashboard", _("Início"), EVERYONE, "inicio"),
    NavItem("web:farm-list", _("Campo"), FARMER, "campo"),
    NavItem("web:diagnosis", _("Diagnóstico"), FARMER, "diagnostico"),
    NavItem("web:review-queue", _("Fila do técnico"), AGRONOMIST, "fila"),
    NavItem("web:market", _("Mercado"), MARKET, "mercado"),
    NavItem("web:prices", _("Preços"), EVERYONE, "precos"),
    NavItem("web:assistant", _("Assistente"), FARMER, "assistente"),
    NavItem("web:notifications", _("Notificações"), EVERYONE, "notificacoes"),
    NavItem("web:account", _("Conta"), EVERYONE, "conta"),
)


def allowed(user, profiles: frozenset[str]) -> bool:
    if not user.is_authenticated:
        return False
    if user.is_staff and profiles is AGRONOMIST:
        return True
    return user.account_type in profiles


def nav_for(user, current_section: str = "") -> list[dict]:
    return [
        {
            "url_name": item.url_name,
            "label": item.label,
            "active": item.section == current_section,
            "section": item.section,
        }
        for item in NAV
        if allowed(user, item.profiles)
    ]
