"""Compras agregadas de insumos pela cooperativa (F3.5, PRD-21.3)."""

from django.db import transaction
from django.db.models import Sum

from apps.accounts.models import Membership
from apps.core.domain.errors import DomainError
from apps.marketplace.application.services import publish_listing
from apps.marketplace.domain.enums import InputRequestStatus, ListingKind
from apps.marketplace.infrastructure.django.models import InputRequest, Listing


def _ensure_member(user, cooperative, *, admin: bool = False) -> None:
    if cooperative.kind != "cooperative":
        raise DomainError("A organização indicada não é uma cooperativa.", "not_cooperative")
    memberships = Membership.objects.filter(user=user, organization=cooperative)
    if admin:
        memberships = memberships.filter(role="admin")
    if not memberships.exists():
        raise DomainError(
            "Só o administrador da cooperativa pode agregar pedidos." if admin else "Não é membro desta cooperativa.",
            "not_admin" if admin else "not_member",
        )


def request_input(*, member, cooperative, description: str, quantity, unit: str) -> InputRequest:
    _ensure_member(member, cooperative)
    if quantity is None or quantity <= 0:
        raise DomainError("A quantidade tem de ser maior que zero.", "non_positive")
    return InputRequest.objects.create(
        member=member, cooperative=cooperative, description=description.strip(), quantity=quantity, unit=unit
    )


@transaction.atomic
def aggregate(*, admin, cooperative, description: str, unit: str, province) -> Listing:
    """Soma os pedidos abertos com a mesma descrição e unidade num único anúncio de procura."""
    _ensure_member(admin, cooperative, admin=True)
    requests = InputRequest.objects.select_for_update().filter(
        cooperative=cooperative,
        status=InputRequestStatus.OPEN.value,
        unit=unit,
        description__iexact=description.strip(),
    )
    total = requests.aggregate(total=Sum("quantity"))["total"]
    if not total:
        raise DomainError("Não há pedidos abertos para agregar.", "nothing_to_aggregate")
    members = requests.values("member").distinct().count()
    listing = publish_listing(
        owner=admin,
        kind=ListingKind.DEMAND.value,
        title=f"Compra agregada: {description.strip()} ({members} membros)"[:140],
        description=f"Pedido agregado da {cooperative.name}.",
        quantity=total,
        unit=unit,
        province=province,
    )
    requests.update(status=InputRequestStatus.AGGREGATED.value, listing=listing)
    return listing
