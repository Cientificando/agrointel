"""Modelos abstratos partilhados (ADR-003: chaves UUID; AG-03 §3: auditoria)."""

import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.domain.enums import DataSource


class TimeStampedModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField("criado em", auto_now_add=True)
    updated_at = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        abstract = True
        ordering = ("-created_at",)


class LiveManager(models.Manager):
    """Esconde os registos eliminados logicamente (F1.4)."""

    def get_queryset(self):
        return super().get_queryset().filter(deleted_at__isnull=True)


class AllObjectsManager(models.Manager):
    """Inclui os registos eliminados logicamente."""


class SyncableModel(models.Model):
    """Entidade sincronizável offline (AG-02 §3): eliminação lógica com `deleted_at`.

    `objects` só devolve registos vivos; `all_objects` inclui os eliminados (para o pull).
    """

    deleted_at = models.DateTimeField("eliminado em", null=True, blank=True)

    objects = LiveManager()
    all_objects = AllObjectsManager()

    class Meta:
        abstract = True

    def live_children(self) -> list["SyncableModel"]:
        return []

    def soft_delete(self, when=None) -> None:
        """PRD-15.4: marca o registo e, em cascata, os dependentes."""
        when = when or timezone.now()
        for child in self.live_children():
            child.soft_delete(when)
        self.deleted_at = when
        # updated_at vem do modelo concreto (TimeStampedModel); o mixin não o declara.
        self.save(update_fields=["deleted_at", "updated_at"])  # type: ignore[misc]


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
