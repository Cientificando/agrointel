"""Painéis de cooperativa, comprador e institucional (F2.6, PRD-12)."""

from decimal import Decimal

from django.db.models import Count, F, Q, Sum

from apps.accounts.domain.enums import AccountType, MembershipRole
from apps.accounts.models import Membership
from apps.core.domain.errors import DomainError
from apps.dashboards.domain import rules
from apps.marketplace.models import Order
from apps.seasons.domain.enums import SeasonStatus
from apps.seasons.models import Harvest, Season


def _kg(value) -> str:
    return str(Decimal(value or 0).quantize(Decimal("0.01")))


def _cooperative_member_ids(user) -> list:
    orgs = Membership.objects.filter(
        user=user, role=MembershipRole.ADMIN.value, organization__kind=AccountType.COOPERATIVE.value
    ).values_list("organization_id", flat=True)
    if not orgs:
        raise DomainError("Não administra nenhuma cooperativa.", "not_cooperative_admin")
    return list(Membership.objects.filter(organization_id__in=list(orgs)).values_list("user_id", flat=True))


def cooperative(user) -> dict:
    """Produção dos membros por cultura e estado das campanhas."""
    members = _cooperative_member_ids(user)
    production = (
        Harvest.objects.filter(season__plot__farm__owner_id__in=members)
        .values(crop=F("season__crop__name"))
        .annotate(harvested_kg=Sum("quantity_kg"), lost_kg=Sum("lost_kg"))
        .order_by("crop")
    )
    statuses = (
        Season.objects.filter(plot__farm__owner_id__in=members)
        .values("status")
        .annotate(seasons=Count("id"))
        .order_by("status")
    )
    return {
        "members": len(members),
        "production": [
            {"crop": row["crop"], "harvested_kg": _kg(row["harvested_kg"]), "lost_kg": _kg(row["lost_kg"])}
            for row in production
        ],
        "seasons_by_status": list(statuses),
    }


def buyer(user) -> dict:
    """Encomendas e fornecedores do comprador."""
    orders = Order.objects.filter(buyer=user)
    by_status = list(orders.values("status").annotate(orders=Count("id")).order_by("status"))
    suppliers = []
    for row in (
        orders.values(supplier=F("seller__full_name")).annotate(orders=Count("id")).order_by("-orders", "supplier")
    ):
        total = sum(
            (o.quantity * o.unit_price_kz for o in orders.filter(seller__full_name=row["supplier"])), Decimal("0")
        )
        suppliers.append({**row, "total_kz": str(total.quantize(Decimal("0.01")))})
    return {"orders_by_status": by_status, "suppliers": suppliers}


def institutional() -> dict:
    """Agregados anonimizados por província e cultura, sem grupos com menos de 10 produtores (AG-05 §2)."""
    raw = list(
        Season.objects.values(province=F("plot__farm__province__name"), crop_name=F("crop__name"))
        .annotate(
            producers=Count("plot__farm__owner", distinct=True),
            active_seasons=Count("id", filter=Q(status=SeasonStatus.ACTIVE.value)),
            harvested_kg=Sum("harvests__quantity_kg"),
        )
        .order_by("province", "crop_name")
    )
    rows: list[dict] = [
        {
            "province": r["province"],
            "crop": r["crop_name"],
            "producers": r["producers"],
            "active_seasons": r["active_seasons"],
            "harvested_kg": _kg(r["harvested_kg"]),
        }
        for r in raw
    ]
    kept, suppressed = rules.suppress_small_groups(rows)
    return {"min_group_size": rules.MIN_GROUP_SIZE, "rows": kept, "suppressed_groups": suppressed}
