from django.conf import settings
from django.db import models

from apps.core.infrastructure.django.models import TimeStampedModel
from apps.messaging.domain.enums import Channel, NotificationStatus


class Notification(TimeStampedModel):
    """Mensagem para um utilizador num canal (PRD-14)."""

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    channel = models.CharField("canal", max_length=16, choices=Channel.choices(), default=Channel.IN_APP.value)
    template = models.CharField("modelo", max_length=48)
    context = models.JSONField("contexto", default=dict, blank=True)
    body = models.TextField("texto")
    status = models.CharField(
        "estado", max_length=16, choices=NotificationStatus.choices(), default=NotificationStatus.PENDING.value
    )
    attempts = models.PositiveSmallIntegerField("tentativas", default=0)
    last_error = models.CharField("último erro", max_length=255, blank=True)
    provider_message_id = models.CharField("ID no fornecedor", max_length=128, blank=True)
    sent_at = models.DateTimeField("enviada em", null=True, blank=True)
    read_at = models.DateTimeField("lida em", null=True, blank=True)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "notificação"
        verbose_name_plural = "notificações"
        indexes = [models.Index(fields=["recipient", "read_at"])]
        constraints = [
            models.CheckConstraint(condition=models.Q(channel__in=Channel.values()), name="notification_channel_valid"),
            models.CheckConstraint(
                condition=models.Q(status__in=NotificationStatus.values()), name="notification_status_valid"
            ),
            models.CheckConstraint(condition=models.Q(attempts__lte=5), name="notification_attempts_max_5"),
        ]

    def __str__(self) -> str:
        return f"{self.get_channel_display()} → {self.recipient_id}: {self.body[:40]}"

    @property
    def owner_id(self):
        return self.recipient_id


class NotificationPreference(TimeStampedModel):
    """Canais externos aceites pelo utilizador. A notificação na aplicação é sempre criada."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notification_pref")
    whatsapp_enabled = models.BooleanField("receber por WhatsApp", default=True)
    sms_enabled = models.BooleanField("receber por SMS", default=False)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "preferência de notificação"
        verbose_name_plural = "preferências de notificação"


class InboundMessage(TimeStampedModel):
    """Mensagem recebida no WhatsApp. O ID do fornecedor garante a idempotência (PRD-17.3)."""

    provider_message_id = models.CharField("ID no fornecedor", max_length=128, unique=True)
    phone = models.CharField("telefone", max_length=16)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    message_type = models.CharField("tipo", max_length=16)
    text = models.TextField("texto", blank=True)
    media_id = models.CharField("media", max_length=128, blank=True)
    reply = models.TextField("resposta", blank=True)
    processed_at = models.DateTimeField("processada em", null=True, blank=True)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "mensagem recebida"
        verbose_name_plural = "mensagens recebidas"
