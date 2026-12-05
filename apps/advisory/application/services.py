"""Casos de uso do assistente agronómico (PRD-13)."""

import hashlib
import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.advisory.domain import rules
from apps.advisory.domain.enums import DocumentStatus, MessageRole
from apps.advisory.domain.ports import FarmerContext, LLMAnswer, LLMProvider, Retriever
from apps.advisory.infrastructure.django.models import Conversation, KnowledgeChunk, KnowledgeDocument, Message
from apps.advisory.infrastructure.llm import FakeLLM, get_llm
from apps.advisory.infrastructure.retrievers import get_retriever
from apps.core.domain.errors import DomainError
from apps.farms.application.services import crop_names
from apps.seasons.application.services import active_farms

logger = logging.getLogger(__name__)


def farmer_context(user) -> FarmerContext:
    """Culturas em curso e província do produtor (AG-04 §2)."""
    crop_ids: set[int] = set()
    for farm in active_farms(owner_id=str(user.pk)):
        crop_ids |= farm.crop_ids
    province = user.province.name if user.province_id else None
    return FarmerContext(province=province, crops=tuple(crop_names(crop_ids)))


def ask(
    *,
    user,
    question: str,
    conversation: Conversation | None = None,
    retriever: Retriever | None = None,
    llm: LLMProvider | None = None,
) -> Message:
    """PRD-13.1–13.4: responde só com excertos validados e cita-os, ou recusa."""
    question = " ".join(question.split())
    if not question:
        raise DomainError("Escreva uma pergunta.", "empty_question")
    since = timezone.now() - timedelta(hours=1)
    asked = Message.objects.filter(conversation__user=user, role=MessageRole.USER.value, created_at__gte=since)
    rules.ensure_under_rate_limit(asked.count())
    if conversation is not None and conversation.user_id != user.id:
        raise DomainError("Conversa não encontrada.", "not_found")

    passages = (retriever or get_retriever()).search(question, k=rules.TOP_K)
    if not passages:
        answer = LLMAnswer(text=rules.NO_SOURCE_ANSWER, refused=True)
    else:
        provider = llm or get_llm()
        try:
            answer = provider.answer(question=question, passages=passages, context=farmer_context(user))
        except Exception:
            logger.exception("Falha no fornecedor do assistente; resposta extrativa como recurso.")
            answer = FakeLLM().answer(question=question, passages=passages, context=FarmerContext())
    cited = answer.cited or (() if answer.refused else tuple(range(1, len(passages) + 1)))
    citations = [
        {"document_id": p.document_id, "title": p.title, "source": p.source, "chunk_id": p.chunk_id}
        for i, p in enumerate(passages, start=1)
        if i in cited
    ]
    with transaction.atomic():
        if conversation is None:
            conversation = Conversation.objects.create(user=user, title=question[:140])
        Message.objects.create(conversation=conversation, role=MessageRole.USER.value, content=question)
        reply = Message.objects.create(
            conversation=conversation,
            role=MessageRole.ASSISTANT.value,
            content=answer.text,
            citations=[] if answer.refused else citations,
            refused=answer.refused,
        )
        conversation.save(update_fields=["updated_at"])
    return reply


@transaction.atomic
def ingest_document(
    *, title: str, text: str, source: str, filename: str = "", validated_by: str = "", source_url: str = ""
) -> tuple[KnowledgeDocument, bool]:
    """Idempotente por conteúdo. Sem 'validado por' o documento fica em rascunho (PRD-13.2)."""
    digest = hashlib.sha256(text.encode()).hexdigest()
    existing = KnowledgeDocument.objects.filter(content_hash=digest).first()
    if existing is not None:
        return existing, False
    chunks = rules.chunk_text(text)
    if not chunks:
        raise DomainError(f"O ficheiro {filename or title} não tem texto.", "empty_document")
    document = KnowledgeDocument.objects.create(
        title=title,
        source=source,
        source_url=source_url,
        original_filename=filename,
        content_hash=digest,
        validated_by=validated_by,
        validated_on=timezone.localdate() if validated_by else None,
        status=DocumentStatus.VALIDATED.value if validated_by else DocumentStatus.DRAFT.value,
    )
    KnowledgeChunk.objects.bulk_create(
        KnowledgeChunk(document=document, position=i, text=chunk) for i, chunk in enumerate(chunks)
    )
    return document, True
