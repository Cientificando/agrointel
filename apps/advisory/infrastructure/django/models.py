from django.conf import settings
from django.db import models

from apps.advisory.domain.enums import DocumentStatus, MessageRole
from apps.core.infrastructure.django.models import TimeStampedModel


class KnowledgeDocument(TimeStampedModel):
    """Ficha técnica da base de conhecimento. Só entra nas respostas depois de validada (PRD-13.2)."""

    title = models.CharField("título", max_length=200)
    source = models.CharField("fonte", max_length=200, help_text="Instituição e publicação de origem.")
    source_url = models.URLField("ligação da fonte", blank=True)
    validated_by = models.CharField("validado por (técnico)", max_length=120, blank=True)
    validated_on = models.DateField("data da validação", null=True, blank=True)
    status = models.CharField(
        "estado", max_length=16, choices=DocumentStatus.choices(), default=DocumentStatus.DRAFT.value
    )
    original_filename = models.CharField("ficheiro original", max_length=255, blank=True)
    content_hash = models.CharField("hash do conteúdo", max_length=64, unique=True)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "documento da base de conhecimento"
        verbose_name_plural = "base de conhecimento"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=DocumentStatus.values()), name="knowledge_status_valid"
            ),
            models.CheckConstraint(
                condition=~models.Q(status="validated")
                | (~models.Q(validated_by="") & models.Q(validated_on__isnull=False)),
                name="knowledge_validated_requires_author_and_date",
            ),
        ]

    def __str__(self) -> str:
        return self.title


class KnowledgeChunk(TimeStampedModel):
    document = models.ForeignKey(KnowledgeDocument, on_delete=models.CASCADE, related_name="chunks")
    position = models.PositiveIntegerField("posição")
    text = models.TextField("texto")

    class Meta(TimeStampedModel.Meta):
        verbose_name = "excerto"
        ordering = ("position",)
        constraints = [models.UniqueConstraint(fields=["document", "position"], name="unique_chunk_position")]


class Conversation(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversations")
    title = models.CharField("título", max_length=140)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "conversa"
        ordering = ("-updated_at",)

    @property
    def owner_id(self):
        return self.user_id


class Message(TimeStampedModel):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField("papel", max_length=16, choices=MessageRole.choices())
    content = models.TextField("texto")
    citations = models.JSONField("citações", default=list, blank=True)
    refused = models.BooleanField("recusa", default=False)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "mensagem"
        ordering = ("created_at",)
        constraints = [
            models.CheckConstraint(condition=models.Q(role__in=MessageRole.values()), name="message_role_valid")
        ]
