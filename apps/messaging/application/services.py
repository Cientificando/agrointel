"""Casos de uso das notificações (PRD-14)."""

import logging
from functools import partial

from django.db import transaction
from django.utils import timezone

from apps.core.domain.errors import DomainError
from apps.messaging.domain.enums import Channel, NotificationStatus
from apps.messaging.domain.ports import GatewayError
from apps.messaging.domain.rules import MAX_ATTEMPTS
from apps.messaging.domain.templates import render
from apps.messaging.infrastructure.django.models import Notification, NotificationPreference
from apps.messaging.infrastructure.gateways import get_sms_gateway, get_whatsapp_gateway

logger = logging.getLogger(__name__)


def preferences_for(user) -> NotificationPreference:
    pref, _ = NotificationPreference.objects.get_or_create(user=user)
    return pref


@transaction.atomic
def notify(*, recipient, template: str, context: dict, external: bool = True) -> list[Notification]:
    """PRD-14.1: cria sempre a notificação na aplicação e, conforme as preferências, as externas.

    O envio externo é agendado depois do commit (tarefa Celery com o ID).
    """
    body = render(template, context)
    created = [
        Notification.objects.create(
            recipient=recipient,
            channel=Channel.IN_APP.value,
            template=template,
            context=context,
            body=body,
            status=NotificationStatus.SENT.value,
            sent_at=timezone.now(),
        )
    ]
    if external:
        pref = preferences_for(recipient)
        channels = [c for c, on in ((Channel.WHATSAPP, pref.whatsapp_enabled), (Channel.SMS, pref.sms_enabled)) if on]
        for channel in channels:
            notification = Notification.objects.create(
                recipient=recipient, channel=channel.value, template=template, context=context, body=body
            )
            created.append(notification)
            transaction.on_commit(partial(_schedule, str(notification.pk)))
    return created


def send_direct_sms(*, to: str, text: str) -> str:
    """SMS transacional que não fica gravado (ex.: OTP, PRD-01.4). Erros chegam ao cliente sanitizados."""
    try:
        return get_sms_gateway().send_sms(to=to, text=text)
    except GatewayError as exc:
        logger.warning("Falha no envio de SMS direto: %s", exc)
        raise DomainError("Não foi possível enviar o SMS. Tente novamente dentro de momentos.", "sms_failed") from exc


def _schedule(notification_id: str) -> None:
    from apps.messaging.tasks import deliver_notification

    deliver_notification.delay(notification_id)


def deliver(notification_id: str) -> Notification:
    """Uma tentativa de envio. Idempotente: uma notificação enviada não volta a sair (PRD-14.2)."""
    with transaction.atomic():
        n = Notification.objects.select_for_update().select_related("recipient").get(pk=notification_id)
        if n.status == NotificationStatus.SENT or n.attempts >= MAX_ATTEMPTS:
            return n
        n.attempts += 1
        try:
            if n.channel == Channel.WHATSAPP:
                provider_id = get_whatsapp_gateway().send(to=n.recipient.phone, text=n.body)
            elif n.channel == Channel.SMS:
                provider_id = get_sms_gateway().send_sms(to=n.recipient.phone, text=n.body)
            else:
                provider_id = ""
        except GatewayError as exc:
            n.status, n.last_error = NotificationStatus.FAILED.value, str(exc)[:255]
        except Exception:
            logger.exception("Erro inesperado ao enviar a notificação %s", n.pk)
            n.status, n.last_error = NotificationStatus.FAILED.value, "Erro inesperado no envio."
        else:
            n.status, n.provider_message_id, n.last_error = NotificationStatus.SENT.value, provider_id, ""
            n.sent_at = timezone.now()
        n.save()
    return n


def mark_read(*, user, notification: Notification) -> Notification:
    """PRD-14.3."""
    if notification.recipient_id == user.id and notification.read_at is None:
        notification.read_at = timezone.now()
        notification.save(update_fields=["read_at", "updated_at"])
    return notification


def mark_all_read(*, user) -> int:
    return Notification.objects.filter(recipient=user, read_at__isnull=True).update(read_at=timezone.now())
