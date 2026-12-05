"""Portas do assistente (AG-04 §2, ADR-013)."""

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class Passage:
    chunk_id: str
    document_id: str
    title: str
    source: str
    text: str
    score: float


@dataclass(frozen=True)
class FarmerContext:
    province: str | None = None
    crops: tuple[str, ...] = ()


@dataclass(frozen=True)
class LLMAnswer:
    text: str
    cited: tuple[int, ...] = field(default_factory=tuple)  # índices (1..n) dos excertos citados
    refused: bool = False


@runtime_checkable
class Retriever(Protocol):
    def search(self, query: str, *, k: int = 4) -> list[Passage]: ...


@runtime_checkable
class LLMProvider(Protocol):
    def answer(self, *, question: str, passages: list[Passage], context: FarmerContext) -> LLMAnswer: ...
