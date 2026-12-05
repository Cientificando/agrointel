"""Modelos abstratos partilhados (ADR-003: chaves UUID; AG-03 §3: auditoria)."""

import uuid

from django.conf import settings
from django.db import models

from apps.core.domain.enums import DataSource


class TimeStampedModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField("criado em", auto_now_add=True)
    updated_at = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        abstract = True
        ordering = ("-created_at",)


class TrackedModel(TimeStampedModel):
    """Registo com autor e canal de origem."""

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="criado por",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    source = models.CharField("origem", max_length=16, choices=DataSource.choices(), default=DataSource.APP.value)

    class Meta(TimeStampedModel.Meta):
        abstract = True


class FeatureFlag(TimeStampedModel):
    """Liga ou desliga uma funcionalidade de F2/F3 sem novo deploy (ADR-011)."""

    key = models.SlugField("chave", max_length=48, unique=True)
    is_active = models.BooleanField("ativa", default=False)
    description = models.CharField("descrição", max_length=200, blank=True)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "funcionalidade (flag)"
        verbose_name_plural = "funcionalidades (flags)"
        ordering = ("key",)

    def __str__(self) -> str:
        return f"{self.key} ({'ativa' if self.is_active else 'desligada'})"
