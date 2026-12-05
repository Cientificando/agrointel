"""Casos de uso de logística (F3.4)."""

from django.db import transaction
from django.db.models import Q

from apps.core.domain.errors import DomainError
from apps.logistics.domain import rules
from apps.logistics.domain.enums import FreightStatus, ProposalStatus
from apps.logistics.infrastructure.django.models import Carrier, FreightProposal, FreightRequest


def request_freight(*, requester, **data) -> FreightRequest:
    rules.ensure_valid_request(cargo_kg=data["cargo_kg"], start=data["window_start"], end=data["window_end"])
    order = data.get("order")
    if order is not None and requester.id not in (order.seller_id, order.buyer_id):
        raise DomainError("Só pode ligar o frete a uma encomenda sua.", "not_party")
    return FreightRequest.objects.create(requester=requester, **data)


def save_carrier(*, user, provinces=(), **data) -> Carrier:
    rules.ensure_transporter(user.account_type)
    carrier, _ = Carrier.objects.update_or_create(user=user, defaults=data)
    carrier.provinces.set(provinces)
    return carrier


def open_requests():
    return FreightRequest.objects.filter(status=FreightStatus.OPEN.value).select_related(
        "origin_province", "destination_province"
    )


def routes() -> list[dict]:
    """PRD-21.1: pedidos abertos agrupados por rota."""
    by_id = {str(r.pk): r for r in open_requests()}
    legs = [
        rules.FreightLeg(
            id=key,
            origin=r.origin_province_id,
            destination=r.destination_province_id,
            start=r.window_start,
            end=r.window_end,
            cargo_kg=r.cargo_kg,
        )
        for key, r in by_id.items()
    ]
    result = []
    for group in rules.route_groups(legs):
        first = by_id[group[0].id]
        result.append(
            {
                "origin": first.origin_province.name,
                "destination": first.destination_province.name,
                "window_start": min(leg.start for leg in group),
                "window_end": max(leg.end for leg in group),
                "total_cargo_kg": sum(leg.cargo_kg for leg in group),
                "requests": [leg.id for leg in group],
            }
        )
    return result


@transaction.atomic
def propose(*, carrier, request: FreightRequest, price_kz, message: str = "") -> FreightProposal:
    rules.ensure_transporter(carrier.account_type)
    request = FreightRequest.objects.select_for_update().get(pk=request.pk)
    rules.ensure_can_propose(
        status=request.status, requester_id=request.requester_id, carrier_id=carrier.id, price_kz=price_kz
    )
    if FreightProposal.objects.filter(request=request, carrier=carrier).exists():
        raise DomainError("Já fez uma proposta para este frete.", "already_proposed")
    return FreightProposal.objects.create(request=request, carrier=carrier, price_kz=price_kz, message=message)


@transaction.atomic
def accept(*, proposal: FreightProposal, by_user) -> FreightProposal:
    request = FreightRequest.objects.select_for_update().get(pk=proposal.request_id)
    if request.requester_id != by_user.id:
        raise DomainError("Só quem pediu o frete pode aceitar propostas.", "not_owner")
    if request.status != FreightStatus.OPEN or proposal.status != ProposalStatus.PENDING:
        raise DomainError("Esta proposta já não pode ser aceite.", "proposal_not_pending")
    proposal.status = ProposalStatus.ACCEPTED.value
    proposal.save(update_fields=["status", "updated_at"])
    request.proposals.exclude(pk=proposal.pk).update(status=ProposalStatus.DECLINED.value)
    request.status = FreightStatus.ASSIGNED.value
    request.save(update_fields=["status", "updated_at"])
    return proposal


def visible_proposals(user):
    return FreightProposal.objects.filter(Q(carrier=user) | Q(request__requester=user)).select_related("request")
