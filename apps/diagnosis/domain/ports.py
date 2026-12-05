"""Porta do classificador de imagens (ADR-006)."""

from dataclasses import dataclass
from typing import IO, Protocol, runtime_checkable


@dataclass(frozen=True)
class Prediction:
    pest_code: str | None
    confidence: float
    model_version: str


@runtime_checkable
class Classifier(Protocol):
    def predict(self, image: IO[bytes], crop_code: str | None = None) -> Prediction: ...
