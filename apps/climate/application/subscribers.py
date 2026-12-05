from apps.core.application.events import subscribe
from apps.diagnosis.domain.events import DiagnosisConfirmed, DiagnosisCorrected, DiagnosisReviewed

from . import services


def on_diagnosis_reviewed(event: DiagnosisReviewed) -> None:
    """AG-01 §4: DiagnosisConfirmed → Clima (mapa de pragas)."""
    services.record_pest_observation(
        diagnosis_id=event.diagnosis_id,
        pest_code=event.pest_code,
        pest_name=event.pest_name,
        province_id=int(event.province_id) if event.province_id else None,
        municipality_id=int(event.municipality_id) if event.municipality_id else None,
    )


def register() -> None:
    subscribe(DiagnosisConfirmed, on_diagnosis_reviewed)
    subscribe(DiagnosisCorrected, on_diagnosis_reviewed)
