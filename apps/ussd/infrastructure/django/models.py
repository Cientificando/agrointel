from django.db import models

from apps.core.infrastructure.django.models import TimeStampedModel


class UssdSession(TimeStampedModel):
    """Sessão do agregador. Guarda a colheita criada para o mesmo pedido não a duplicar (PRD-22.2)."""

    session_id = models.CharField("sessão", max_length=120, unique=True)
    phone = models.CharField("telefone", max_length=16)
    last_text = models.CharField("último texto", max_length=200, blank=True)
    harvest = models.ForeignKey("seasons.Harvest", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")

    class Meta(TimeStampedModel.Meta):
        verbose_name = "sessão USSD"
        verbose_name_plural = "sessões USSD"
