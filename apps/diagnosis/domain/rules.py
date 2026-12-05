"""Política de decisão do diagnóstico (AG-04 §1, ADR-007, RD-08)."""

from .enums import DiagnosisStatus

MAX_IMAGE_BYTES = 8 * 1024 * 1024


def decide_status(*, confidence: float, pest_known: bool, threshold: float) -> DiagnosisStatus:
    """Automático só com praga conhecida e confiança ≥ limiar; caso contrário, técnico."""
    if pest_known and confidence >= threshold:
        return DiagnosisStatus.AUTO
    return DiagnosisStatus.PENDING_REVIEW


def review_outcome(*, predicted_pest_id, reviewed_pest_id) -> DiagnosisStatus:
    if predicted_pest_id is not None and predicted_pest_id == reviewed_pest_id:
        return DiagnosisStatus.CONFIRMED
    return DiagnosisStatus.CORRECTED


def treatments_visible(status: str) -> bool:
    """Nunca mostrar tratamentos a partir de uma previsão incerta."""
    return status != DiagnosisStatus.PENDING_REVIEW
