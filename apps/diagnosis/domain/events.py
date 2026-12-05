"""Eventos da sanidade vegetal (AG-01 §4)."""

from dataclasses import dataclass

from apps.core.domain.events import DomainEvent


@dataclass(frozen=True)
class DiagnosisReviewed(DomainEvent):
    diagnosis_id: str
    owner_id: str
    pest_code: str
    pest_name: str
    municipality_id: str | None = None
    province_id: str | None = None


@dataclass(frozen=True)
class DiagnosisConfirmed(DiagnosisReviewed):
    """O técnico confirmou a praga prevista."""


@dataclass(frozen=True)
class DiagnosisCorrected(DiagnosisReviewed):
    """O técnico corrigiu a praga prevista."""
