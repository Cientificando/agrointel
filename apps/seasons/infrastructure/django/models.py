from django.db import models

from apps.core.domain.enums import DataSource
from apps.core.infrastructure.django.models import SyncableModel, TimeStampedModel, TrackedModel
from apps.seasons.domain.enums import ActivityKind, HarvestQuality, SeasonStatus


class Season(SyncableModel, TrackedModel):
    plot = models.ForeignKey("farms.Plot", on_delete=models.CASCADE, related_name="seasons")
    crop = models.ForeignKey("farms.Crop", on_delete=models.PROTECT, verbose_name="cultura")
    variety = models.CharField("variedade", max_length=80, blank=True)
    status = models.CharField(
        "estado", max_length=16, choices=SeasonStatus.choices(), default=SeasonStatus.PLANNED.value
    )
    planting_date = models.DateField("data de sementeira", null=True, blank=True)
    expected_harvest_date = models.DateField("colheita prevista", null=True, blank=True)
    closed_at = models.DateField("encerrada em", null=True, blank=True)
    notes = models.TextField("notas", blank=True)

    class Meta(TrackedModel.Meta):
        verbose_name = "campanha"
        indexes = [models.Index(fields=["updated_at"], name="season_updated_idx")]
        constraints = [
            models.CheckConstraint(condition=models.Q(status__in=SeasonStatus.values()), name="season_status_valid"),
            models.CheckConstraint(
                condition=models.Q(expected_harvest_date__isnull=True)
                | models.Q(planting_date__isnull=True)
                | models.Q(expected_harvest_date__gte=models.F("planting_date")),
                name="season_harvest_after_planting",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.crop} · {self.plot}"

    def live_children(self) -> list[SyncableModel]:
        return [*self.activities.all(), *self.harvests.all()]

    @property
    def owner_id(self):
        return self.plot.farm.owner_id


class Activity(SyncableModel, TimeStampedModel):
    season = models.ForeignKey(Season, on_delete=models.CASCADE, related_name="activities")
    kind = models.CharField("tipo", max_length=16, choices=ActivityKind.choices())
    date = models.DateField("data")
    description = models.CharField("descrição", max_length=255, blank=True)
    cost_kz = models.DecimalField("custo (Kz)", max_digits=14, decimal_places=2, default=0)
    labor_days = models.DecimalField("dias de trabalho", max_digits=8, decimal_places=2, default=0)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "atividade"
        ordering = ("-date",)
        indexes = [models.Index(fields=["updated_at"], name="activity_updated_idx")]
        constraints = [
            models.CheckConstraint(condition=models.Q(kind__in=ActivityKind.values()), name="activity_kind_valid"),
            models.CheckConstraint(condition=models.Q(cost_kz__gte=0), name="activity_cost_non_negative"),
            models.CheckConstraint(condition=models.Q(labor_days__gte=0), name="activity_labor_non_negative"),
        ]

    @property
    def owner_id(self):
        return self.season.owner_id


class Harvest(SyncableModel, TimeStampedModel):
    season = models.ForeignKey(Season, on_delete=models.CASCADE, related_name="harvests")
    date = models.DateField("data")
    quantity_kg = models.DecimalField("quantidade (kg)", max_digits=12, decimal_places=2)
    quality = models.CharField(
        "qualidade", max_length=1, choices=HarvestQuality.choices(), default=HarvestQuality.A.value
    )
    lost_kg = models.DecimalField("perdas (kg)", max_digits=12, decimal_places=2, default=0)
    source = models.CharField("origem", max_length=16, choices=DataSource.choices(), default=DataSource.APP.value)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "colheita"
        ordering = ("-date",)
        indexes = [models.Index(fields=["updated_at"], name="harvest_updated_idx")]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quality__in=HarvestQuality.values()), name="harvest_quality_valid"
            ),
            models.CheckConstraint(condition=models.Q(quantity_kg__gte=0), name="harvest_qty_non_negative"),
            models.CheckConstraint(condition=models.Q(lost_kg__gte=0), name="harvest_lost_non_negative"),
            models.CheckConstraint(condition=models.Q(source__in=DataSource.values()), name="harvest_source_valid"),
        ]

    @property
    def owner_id(self):
        return self.season.owner_id
