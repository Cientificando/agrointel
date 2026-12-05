"""Score agrícola e acesso de parceiros (F3.1, ADR-016)."""

from decimal import Decimal

from django.db.models import Avg, Count, Q, Sum
from django.utils import timezone

from apps.accounts.application.services import has_active_consent
from apps.core.domain.errors import DomainError
from apps.finance.domain import keys, scorecard
from apps.finance.infrastructure.django.models import AccessLog, PartnerApiKey
from apps.marketplace.domain.enums import OrderStatus
from apps.marketplace.models import Order, Review
from apps.seasons.domain.enums import SeasonStatus
from apps.seasons.models import Harvest, Season


def _yield(season, harvested_kg) -> float | None:
    kg = harvested_kg or Decimal("0")
    area = season.plot.area_ha
    return float(kg / area) if area and kg else None


def score_inputs(user) -> scorecard.ScoreInputs:
    seasons = list(
        Season.objects.filter(plot__farm__owner=user)
        .select_related("plot__farm")
        .annotate(n_activities=Count("activities", distinct=True))
    )
    # Somas das colheitas agregadas à parte (a junção com atividades multiplicaria as linhas).
    harvested = dict(Harvest.objects.filter(season__in=seasons).values_list("season").annotate(kg=Sum("quantity_kg")))
    completed = [s for s in seasons if s.status == SeasonStatus.HARVESTED]
    regularity = sum(s.n_activities for s in seasons) / len(seasons) if seasons else 0.0
    ratios = []
    for season in completed:
        own = _yield(season, harvested.get(season.pk))
        if own is None:
            continue
        peers = (
            Season.objects.filter(
                status=SeasonStatus.HARVESTED.value,
                crop_id=season.crop_id,
                plot__farm__province_id=season.plot.farm.province_id,
            )
            .select_related("plot")
            .annotate(harvested_kg=Sum("harvests__quantity_kg"))
        )
        med = scorecard.median([y for y in (_yield(p, p.harvested_kg) for p in peers) if y is not None])
        if med:
            ratios.append(own / med)
    reviews = Review.objects.filter(target=user).aggregate(avg=Avg("rating"), n=Count("id"))
    delivered = Order.objects.filter(Q(seller=user) | Q(buyer=user), status=OrderStatus.DELIVERED.value).count()
    return scorecard.ScoreInputs(
        completed_seasons=len(completed),
        activities_per_season=round(regularity, 2),
        productivity_ratio=round(sum(ratios) / len(ratios), 4) if ratios else None,
        delivered_orders=delivered,
        average_rating=float(reviews["avg"]) if reviews["avg"] is not None else None,
        reviews=reviews["n"],
    )


def score_for(user) -> dict:
    result = scorecard.compute(score_inputs(user))
    return {
        "farmer": str(user.pk),
        "score": result.score,
        "score_version": result.score_version,
        "reasons": [{"factor": r.factor, "points": r.points, "text": r.text} for r in result.reasons],
        "computed_at": timezone.now().isoformat(),
    }


def authenticate_key(raw: str) -> PartnerApiKey | None:
    prefix = keys.prefix_of(raw or "")
    if prefix is None:
        return None
    key = (
        PartnerApiKey.objects.select_related("organization")
        .filter(prefix=prefix, key_hash=keys.hash_key(raw), is_active=True)
        .first()
    )
    if key is not None:
        PartnerApiKey.objects.filter(pk=key.pk).update(last_used_at=timezone.now())
    return key


def partner_read(*, key: PartnerApiKey, farmer, resource: str, scope: str, consent_scope: str = "credit"):
    """PRD-19.1 e 19.4: escopo da chave + consentimento ativo verificado agora; o acesso fica registado."""
    allowed = scope in (key.scopes or []) and has_active_consent(
        user_id=farmer.pk, scope=consent_scope, organization_id=key.organization_id
    )
    AccessLog.objects.create(
        organization_id=key.organization_id, api_key=key, farmer=farmer, resource=resource, allowed=allowed
    )
    if not allowed:
        raise PermissionError("Sem consentimento ativo do produtor para esta instituição.")


def create_key(*, organization, name: str, scopes: list[str]) -> tuple[PartnerApiKey, str]:
    if not scopes:
        raise DomainError("Indique pelo menos um escopo.", "missing_scope")
    raw, prefix, digest = keys.new_key()
    key = PartnerApiKey.objects.create(
        organization=organization, name=name, prefix=prefix, key_hash=digest, scopes=sorted(set(scopes))
    )
    return key, raw


def access_history(user) -> list[dict]:
    """AG-05 §3: o produtor vê quem acedeu aos seus dados."""
    rows = []
    for log in AccessLog.objects.filter(farmer=user).select_related("organization")[:100]:
        rows.append(
            {
                "organization": log.organization.name,
                "resource": log.resource,
                "allowed": log.allowed,
                "at": log.created_at.isoformat(),
            }
        )
    return rows
