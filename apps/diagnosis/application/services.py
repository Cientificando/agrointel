"""Casos de uso do diagnóstico (PRD-04)."""

import logging
from decimal import Decimal

from django.conf import settings
from django.db import transaction

from apps.core.application.events import publish
from apps.core.domain.errors import DomainError
from apps.diagnosis.domain import rules
from apps.diagnosis.domain.enums import DiagnosisStatus
from apps.diagnosis.domain.events import DiagnosisConfirmed, DiagnosisCorrected
from apps.diagnosis.domain.ports import Classifier
from apps.diagnosis.infrastructure.classifiers import get_classifier
from apps.diagnosis.infrastructure.django.models import Diagnosis, Pest

logger = logging.getLogger(__name__)


@transaction.atomic
def submit_diagnosis(*, owner, image, crop=None, season=None, source="app") -> Diagnosis:
    """PRD-04.1: valida tamanho e dono da campanha, guarda e classifica."""
    if image.size > rules.MAX_IMAGE_BYTES:
        raise DomainError("Imagem demasiado grande (máximo 8 MB).", "image_too_large")
    if season is not None and season.owner_id != owner.id:
        raise DomainError("Campanha inválida.", "not_owner")
    if season is not None and crop is None:
        crop = season.crop
    diagnosis = Diagnosis.objects.create(
        owner=owner, created_by=owner, image=image, crop=crop, season=season, source=source
    )
    return run_diagnosis(diagnosis)


def run_diagnosis(diagnosis: Diagnosis, classifier: Classifier | None = None) -> Diagnosis:
    """PRD-04.2/04.3/04.6. Falha do classificador nunca bloqueia o produtor."""
    try:
        classifier = classifier or get_classifier()
        crop_code = diagnosis.crop.code if diagnosis.crop is not None else None
        with diagnosis.image.open("rb") as fh:
            prediction = classifier.predict(fh, crop_code=crop_code)
    except Exception:
        logger.exception("Falha no classificador para o diagnóstico %s", diagnosis.pk)
        diagnosis.status = rules.DiagnosisStatus.PENDING_REVIEW.value
        diagnosis.save(update_fields=["status", "updated_at"])
        return diagnosis

    pest = Pest.objects.filter(code=prediction.pest_code).first() if prediction.pest_code else None
    confidence = max(0.0, min(1.0, prediction.confidence))
    diagnosis.predicted_pest = pest
    diagnosis.confidence = Decimal(str(round(confidence, 4)))
    diagnosis.model_version = prediction.model_version
    diagnosis.status = rules.decide_status(
        confidence=confidence, pest_known=pest is not None, threshold=settings.DIAGNOSIS_REVIEW_THRESHOLD
    ).value
    diagnosis.save()
    return diagnosis


@transaction.atomic
def review(diagnosis: Diagnosis, *, reviewer, pest: Pest, notes: str = "") -> Diagnosis:
    """PRD-04.5."""
    diagnosis.final_pest = pest
    diagnosis.reviewed_by = reviewer
    diagnosis.reviewer_notes = notes
    diagnosis.status = rules.review_outcome(
        predicted_pest_id=diagnosis.predicted_pest_id, reviewed_pest_id=pest.id
    ).value
    diagnosis.save()
    # PRD-04.5 / AG-01 §4: o messaging notifica o produtor; o clima conta a pressão de praga.
    farm = diagnosis.season.plot.farm if diagnosis.season is not None else None
    event_cls = DiagnosisConfirmed if diagnosis.status == DiagnosisStatus.CONFIRMED else DiagnosisCorrected
    publish(
        event_cls(
            diagnosis_id=str(diagnosis.pk),
            owner_id=str(diagnosis.owner_id),
            pest_code=pest.code,
            pest_name=pest.name,
            municipality_id=str(farm.municipality_id) if farm and farm.municipality_id else None,
            province_id=str(farm.province_id) if farm else None,
        )
    )
    return diagnosis
