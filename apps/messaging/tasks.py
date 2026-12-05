"""Tarefas Celery do envio de notificações (ADR-012: recebem o ID, são idempotentes)."""

from celery import shared_task

from apps.messaging.application import services
from apps.messaging.domain.enums import NotificationStatus
from apps.messaging.domain.rules import retry_delay, should_retry


@shared_task(name="messaging.deliver_notification")
def deliver_notification(notification_id: str) -> str:
    """PRD-14.2: em falha, reagenda com espera exponencial até 5 tentativas."""
    notification = services.deliver(notification_id)
    if notification.status == NotificationStatus.FAILED and should_retry(notification.attempts):
        deliver_notification.apply_async((notification_id,), countdown=retry_delay(notification.attempts))
    return notification.status


@shared_task(name="messaging.process_inbound")
def process_inbound(inbound_id: str) -> str:
    """F1.9: responde a uma mensagem recebida no WhatsApp (idempotente)."""
    from apps.messaging.application import bot

    return bot.process(inbound_id).reply[:60]
