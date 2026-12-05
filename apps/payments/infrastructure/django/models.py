from django.conf import settings
from django.db import models

from apps.core.infrastructure.django.models import TimeStampedModel
from apps.payments.domain.enums import PaymentStatus


class PaymentIntent(TimeStampedModel):
    """Intenção de pagamento de uma encomenda (PRD-07.6, PRD-09)."""

    payer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="payments")
    order = models.ForeignKey(
        "marketplace.Order", on_delete=models.PROTECT, null=True, blank=True, related_name="payments"
    )
    amount_kz = models.DecimalField("valor (Kz)", max_digits=16, decimal_places=2)
    status = models.CharField(
        "estado", max_length=16, choices=PaymentStatus.choices(), default=PaymentStatus.PENDING.value
    )
    idempotency_key = models.CharField("chave de idempotência", max_length=80)
    provider = models.CharField("fornecedor", max_length=32)
    provider_reference = models.CharField("referência no fornecedor", max_length=120, blank=True)
    instructions = models.CharField("instruções ao pagador", max_length=255, blank=True)
    paid_amount_kz = models.DecimalField("valor recebido (Kz)", max_digits=16, decimal_places=2, null=True, blank=True)
    failure_reason = models.CharField("motivo da falha", max_length=64, blank=True)
    paid_at = models.DateTimeField("pago em", null=True, blank=True)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "pagamento"
        constraints = [
            models.UniqueConstraint(fields=["payer", "idempotency_key"], name="payment_idempotency_per_payer"),
            models.UniqueConstraint(
                fields=["order"], condition=models.Q(status="paid"), name="one_paid_payment_per_order"
            ),
            models.CheckConstraint(condition=models.Q(status__in=PaymentStatus.values()), name="payment_status_valid"),
            models.CheckConstraint(condition=models.Q(amount_kz__gt=0), name="payment_amount_positive"),
        ]

    @property
    def owner_id(self):
        return self.payer_id


class PaymentEvent(TimeStampedModel):
    """Evento de webhook já processado (idempotência, PRD-09.2)."""

    provider = models.CharField("fornecedor", max_length=32)
    event_id = models.CharField("ID do evento", max_length=120)
    intent = models.ForeignKey(PaymentIntent, on_delete=models.CASCADE, null=True, blank=True, related_name="events")
    payload = models.JSONField("conteúdo", default=dict)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "evento de pagamento"
        constraints = [models.UniqueConstraint(fields=["provider", "event_id"], name="payment_event_unique")]
