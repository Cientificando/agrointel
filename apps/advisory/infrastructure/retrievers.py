"""Adaptadores da porta Retriever (ADR-013). Só pesquisam documentos validados (PRD-13.2)."""

from django.conf import settings
from django.utils.module_loading import import_string

from apps.advisory.domain import rules
from apps.advisory.domain.enums import DocumentStatus
from apps.advisory.domain.ports import Passage, Retriever
from apps.advisory.infrastructure.django.models import KnowledgeChunk


def _validated_chunks():
    return KnowledgeChunk.objects.filter(document__status=DocumentStatus.VALIDATED.value).select_related("document")


def _passage(chunk: KnowledgeChunk, score: float) -> Passage:
    return Passage(
        chunk_id=str(chunk.pk),
        document_id=str(chunk.document_id),
        title=chunk.document.title,
        source=chunk.document.source,
        text=chunk.text,
        score=round(score, 4),
    )


class KeywordRetriever:
    """BM25 em Python: funciona em SQLite e é adequado a uma base pequena."""

    def search(self, query: str, *, k: int = rules.TOP_K) -> list[Passage]:
        chunks = list(_validated_chunks())
        scores = rules.bm25_scores(query, [c.text for c in chunks])
        ranked = sorted(zip(scores, chunks, strict=True), key=lambda pair: pair[0], reverse=True)
        return [_passage(chunk, score) for score, chunk in ranked[:k] if score > 0]


class PostgresFullTextRetriever:
    """Pesquisa de texto integral do PostgreSQL com a configuração `portuguese`."""

    def search(self, query: str, *, k: int = rules.TOP_K) -> list[Passage]:
        from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector

        vector = SearchVector("text", config="portuguese")
        search = SearchQuery(query, config="portuguese", search_type="websearch")
        qs = _validated_chunks().annotate(rank=SearchRank(vector, search)).filter(rank__gt=0).order_by("-rank")[:k]
        return [_passage(chunk, float(chunk.rank)) for chunk in qs]


def get_retriever() -> Retriever:
    retriever = import_string(settings.ADVISORY_RETRIEVER)()
    if not isinstance(retriever, Retriever):
        raise TypeError(f"{settings.ADVISORY_RETRIEVER} não implementa Retriever.")
    return retriever
