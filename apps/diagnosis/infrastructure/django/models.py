from django.conf import settings
from django.db import models

from apps.core.infrastructure.django.models import SyncableModel, TrackedModel
from apps.diagnosis.domain.enums import DiagnosisStatus, PestKind


class Pest(models.Model):
    code = models.SlugField("código", max_length=48, unique=True)
    name = models.CharField("nome", max_length=120)
    scientific_name = models.CharField("nome científico", max_length=160, blank=True)
    kind = models.CharField("tipo", max_length=16, choices=PestKind.choices())
    crops = models.ManyToManyField("farms.Crop", related_name="pests", blank=True)
    symptoms = models.TextField("sintomas", blank=True)

    class Meta:
        verbose_name = "praga / doença"
        verbose_name_plural = "pragas e doenças"
        ordering = ("name",)
        constraints = [models.CheckConstraint(condition=models.Q(kind__in=PestKind.values()), name="pest_kind_valid")]

    def __str__(self) -> str:
        return self.name


class Treatment(models.Model):
    """Recomendação validada por técnico. Químico exige cuidados de segurança (PRD-02.3)."""

    pest = models.ForeignKey(Pest, on_delete=models.CASCADE, related_name="treatments")
    title = models.CharField("título", max_length=160)
    instructions = models.TextField("instruções")
    is_chemical = models.BooleanField("tratamento químico", default=False)
    safety_notes = models.TextField("cuidados de segurança", blank=True)
    validated_by = models.CharField("validado por", max_length=120)

    class Meta:
        verbose_name = "tratamento"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(is_chemical=False) | ~models.Q(safety_notes=""),
                name="chemical_treatment_requires_safety",
            ),
            models.CheckConstraint(condition=~models.Q(validated_by=""), name="treatment_validated"),
        ]

    def __str__(self) -> str:
        return self.title


class Diagnosis(SyncableModel, TrackedModel):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="diagnoses")
    season = models.ForeignKey(
        "seasons.Season", on_delete=models.SET_NULL, null=True, blank=True, related_name="diagnoses"
    )
    crop = models.ForeignKey("farms.Crop", on_delete=models.SET_NULL, null=True, blank=True)
    image = models.ImageField("fotografia", upload_to="diagnosis/%Y/%m/")
    predicted_pest = models.ForeignKey(Pest, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    confidence = models.DecimalField("confiança", max_digits=5, decimal_places=4, default=0)
    model_version = models.CharField("versão do modelo", max_length=64, blank=True)
    status = models.CharField(
        "estado", max_length=16, choices=DiagnosisStatus.choices(), default=DiagnosisStatus.PENDING_REVIEW.value
    )
    final_pest = models.ForeignKey(Pest, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    reviewer_notes = models.TextField("notas do técnico", blank=True)

    class Meta(TrackedModel.Meta):
        verbose_name = "diagnóstico"
        indexes = [models.Index(fields=["updated_at"], name="diagnosis_updated_idx")]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=DiagnosisStatus.values()), name="diagnosis_status_valid"
            ),
            models.CheckConstraint(
                condition=models.Q(confidence__gte=0) & models.Q(confidence__lte=1), name="diagnosis_confidence_range"
            ),
        ]

    @property
    def pest(self) -> Pest | None:
        return self.final_pest or self.predicted_pest
