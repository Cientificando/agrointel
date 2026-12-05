"""Bot de WhatsApp (F1.9, PRD-17): recebe, responde e regista cada mensagem uma só vez."""

import io
import logging
from functools import partial

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone
from PIL import Image, UnidentifiedImageError

from apps.climate.models import Alert
from apps.core.domain.errors import DomainError
from apps.core.templatetags.agrointel import num
from apps.diagnosis.application.services import submit_diagnosis
from apps.diagnosis.domain.enums import DiagnosisStatus
from apps.farms.models import Crop
from apps.messaging.domain import bot
from apps.messaging.domain.bot import BotCommand
from apps.messaging.domain.ports import GatewayError
from apps.messaging.infrastructure.django.models import InboundMessage
from apps.messaging.infrastructure.gateways import get_media_downloader, get_whatsapp_gateway
from apps.prices.application.services import summary

logger = logging.getLogger(__name__)


def receive(message: dict) -> InboundMessage | None:
    """Idempotente pelo ID da mensagem (PRD-17.3). Devolve None se já tinha sido recebida."""
    phone = "+" + str(message["from"]).lstrip("+")
    kind = str(message.get("type", "text"))
    inbound, created = InboundMessage.objects.get_or_create(
        provider_message_id=str(message["id"]),
        defaults={
            "phone": phone[:16],
            "user": get_user_model().objects.filter(phone=phone, is_active=True).first(),
            "message_type": kind[:16],
            "text": str((message.get("text") or {}).get("body", ""))[:2000],
            "media_id": str((message.get("image") or {}).get("id", ""))[:128],
        },
    )
    if not created:
        return None
    transaction.on_commit(partial(_schedule, str(inbound.pk)))
    return inbound


def _schedule(inbound_id: str) -> None:
    from apps.messaging.tasks import process_inbound

    process_inbound.delay(inbound_id)


def process(inbound_id: str) -> InboundMessage:
    with transaction.atomic():
        inbound = InboundMessage.objects.select_for_update().select_related("user__province").get(pk=inbound_id)
        if inbound.processed_at is not None:
            return inbound
        inbound.reply = answer(inbound)
        inbound.processed_at = timezone.now()
        inbound.save(update_fields=["reply", "processed_at", "updated_at"])
    try:
        get_whatsapp_gateway().send(to=inbound.phone, text=inbound.reply)
    except GatewayError as exc:
        logger.warning("Resposta do bot não enviada para a mensagem %s: %s", inbound.provider_message_id, exc)
    return inbound


def answer(inbound: InboundMessage) -> str:
    if inbound.user is None:
        return bot.NOT_REGISTERED_TEXT.format(site=settings.SITE_URL.rstrip("/"))
    parsed = bot.parse(inbound.message_type, inbound.text)
    if parsed.command == BotCommand.PRICE:
        return price_reply(inbound.user, parsed.argument)
    if parsed.command == BotCommand.ALERTS:
        return alerts_reply(inbound.user)
    if parsed.command == BotCommand.IMAGE:
        return diagnosis_reply(inbound.user, inbound.media_id)
    if parsed.command == BotCommand.HELP:
        return bot.HELP_TEXT
    return bot.UNKNOWN_TEXT


def price_reply(user, query: str) -> str:
    crops = list(Crop.objects.all())
    crop = next((c for c in crops if bot.matches_crop(query, c.name, c.code)), None)
    if crop is None:
        names = ", ".join(c.name for c in crops[:8])
        return f"Não encontrei essa cultura. Exemplo: PRECO milho. Algumas culturas: {names}."
    where = user.province.name if user.province_id else "todo o país"
    result = summary(crop_id=crop.id, province_id=user.province_id)
    if not result.count:
        return f"Ainda não há preços de {crop.name} registados nos últimos 30 dias ({where})."
    return (
        f"{crop.name} · {where} · últimos 30 dias (Kz/kg): mínimo {num(result.minimum)}, "
        f"mediana {num(result.median)}, máximo {num(result.maximum)} ({result.count} registos)."
    )


def alerts_reply(user) -> str:
    alerts = list(Alert.objects.filter(recipients=user, valid_until__gte=timezone.now()).order_by("-created_at")[:5])
    if not alerts:
        return "Não há alertas ativos para as suas explorações."
    return "Alertas ativos:\n" + "\n".join(f"• {a.message}" for a in alerts)


def diagnosis_reply(user, media_id: str) -> str:
    try:
        content, _mime = get_media_downloader().download(media_id)
        with Image.open(io.BytesIO(content)) as probe:  # validação pelo conteúdo
            probe.verify()
        diagnosis = submit_diagnosis(owner=user, image=ContentFile(content, name="whatsapp.jpg"), source="whatsapp")
    except (GatewayError, UnidentifiedImageError, OSError, SyntaxError):
        return "Não consegui abrir a fotografia. Tente enviar outra, nítida e com boa luz."
    except DomainError as exc:
        return exc.message
    if diagnosis.status == DiagnosisStatus.AUTO and diagnosis.pest is not None:
        return f"Resultado provável: {diagnosis.pest.name}. Veja os detalhes e os cuidados na AgroIntel."
    return "Recebemos a fotografia. Um técnico vai revê-la e enviamos-lhe a resposta aqui."
