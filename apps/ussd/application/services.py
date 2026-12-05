"""Sessão USSD (F3.6): liga a máquina de estados aos dados (preços, alertas, colheitas)."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from apps.climate.models import Alert
from apps.core.templatetags.agrointel import num
from apps.farms.models import Crop
from apps.prices.application.services import summary
from apps.prices.models import PricePoint
from apps.seasons.application.services import record_harvest
from apps.seasons.domain.enums import SeasonStatus
from apps.seasons.models import Season
from apps.ussd.domain import menus
from apps.ussd.domain.menus import Reply, con, end
from apps.ussd.infrastructure.django.models import UssdSession


def handle(*, session_id: str, phone: str, text: str) -> Reply:
    phone = "+" + phone.strip().lstrip("+")
    user = get_user_model().objects.filter(phone=phone, is_active=True).select_related("province").first()
    if user is None:
        return end(menus.NOT_REGISTERED)
    session, _ = UssdSession.objects.get_or_create(session_id=session_id[:120], defaults={"phone": phone[:16]})
    session.last_text = (text or "")[:200]
    session.save(update_fields=["last_text", "updated_at"])
    path = menus.steps(text)
    if not path:
        return con(menus.ROOT)
    head, rest = path[0], path[1:]
    if head == "0":
        return end(menus.BYE)
    if head == "1":
        return _prices(user, rest)
    if head == "2":
        return _alerts(user)
    if head == "3":
        return _harvest(user, session, rest)
    return end(menus.INVALID)


def _price_crops(user) -> list[Crop]:
    """Primeiro as culturas com preços nos últimos 30 dias na província do utilizador; depois o catálogo."""
    since = timezone.localdate() - timedelta(days=30)
    recent = PricePoint.objects.filter(observed_on__gte=since)
    if user.province_id:
        recent = recent.filter(province_id=user.province_id)
    ranked = [row["crop"] for row in recent.values("crop").annotate(n=Count("id")).order_by("-n", "crop")]
    by_id = {c.pk: c for c in Crop.objects.all()}
    ordered = [by_id[i] for i in ranked if i in by_id]
    ordered += [c for c in sorted(by_id.values(), key=lambda c: c.name) if c not in ordered]
    return ordered[:6]


def _prices(user, rest: list[str]) -> Reply:
    crops = _price_crops(user)
    if not rest:
        return con(menus.numbered("Preços: escolha a cultura", [c.name for c in crops]))
    index = menus.pick(rest[0], len(crops))
    if index is None:
        return end(menus.INVALID)
    crop = crops[index]
    where = user.province.name if user.province_id else "Angola"
    result = summary(crop_id=crop.id, province_id=user.province_id)
    if not result.count:
        return end(f"Sem preços de {crop.name} nos últimos 30 dias ({where}).")
    return end(
        f"{crop.name}, {where}, 30 dias (Kz/kg): mín {num(result.minimum)}, mediana {num(result.median)}, "
        f"máx {num(result.maximum)}."
    )


def _alerts(user) -> Reply:
    alerts = Alert.objects.filter(recipients=user, valid_until__gte=timezone.now()).order_by("-created_at")[:3]
    if not alerts:
        return end("Sem alertas ativos para as suas explorações.")
    return end("Alertas:\n" + "\n".join(a.message for a in alerts))


def _harvest(user, session: UssdSession, rest: list[str]) -> Reply:
    seasons = list(
        Season.objects.filter(
            plot__farm__owner=user, status__in=[SeasonStatus.ACTIVE.value, SeasonStatus.PLANNED.value]
        )
        .select_related("crop", "plot")
        .order_by("created_at")[:5]
    )
    if not seasons:
        return end("Não tem campanhas em curso. Registe a campanha na app ou com o agente de campo.")
    if not rest:
        return con(menus.numbered("Colheita: escolha a campanha", [f"{s.crop.name} - {s.plot.name}" for s in seasons]))
    index = menus.pick(rest[0], len(seasons))
    if index is None:
        return end(menus.INVALID)
    season = seasons[index]
    if len(rest) == 1:
        return con("Quantidade colhida (kg):")
    amount = menus.quantity(rest[1])
    if amount is None:
        return end("Quantidade inválida. Use só números, por exemplo 1200.")
    if len(rest) == 2:
        return con(f"Confirmar {num(amount)} kg de {season.crop.name}?\n1 Sim\n2 Não")
    if rest[2] != "1":
        return end("Registo cancelado.")
    with transaction.atomic():
        session = UssdSession.objects.select_for_update().get(pk=session.pk)
        if session.harvest_id is None:  # PRD-22.2: o mesmo pedido não duplica a colheita
            harvest = record_harvest(season, date=timezone.localdate(), quantity_kg=amount, source="ussd")
            session.harvest = harvest
            session.save(update_fields=["harvest", "updated_at"])
    return end(f"Colheita registada: {num(amount)} kg de {season.crop.name}. Obrigado.")
