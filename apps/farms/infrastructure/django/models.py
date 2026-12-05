"""Explorações, parcelas e culturas. Geometria em GeoJSON (ADR-004)."""

from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.core.infrastructure.django.models import SyncableModel, TimeStampedModel, TrackedModel
from apps.farms.domain.enums import CropCategory, Irrigation


class Crop(models.Model):
    code = models.SlugField("código", max_length=32, unique=True)
    name = models.CharField("nome", max_length=64)
    scientific_name = models.CharField("nome científico", max_length=128, blank=True)
    category = models.CharField("categoria", max_length=16, choices=CropCategory.choices())
    typical_cycle_days = models.PositiveIntegerField("ciclo típico (dias)", null=True, blank=True)

    class Meta:
        verbose_name = "cultura"
        ordering = ("name",)
        constraints = [
            models.CheckConstraint(condition=models.Q(category__in=CropCategory.values()), name="crop_category_valid")
        ]

    def __str__(self) -> str:
        return self.name


class Farm(SyncableModel, TrackedModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="dono", on_delete=models.CASCADE, related_name="farms"
    )
    name = models.CharField("nome", max_length=120)
    province = models.ForeignKey("geo.Province", on_delete=models.PROTECT, verbose_name="província")
    municipality = models.ForeignKey(
        "geo.Municipality", on_delete=models.SET_NULL, null=True, blank=True, verbose_name="município"
    )
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    class Meta(TrackedModel.Meta):
        verbose_name = "exploração"
        verbose_name_plural = "explorações"
        indexes = [models.Index(fields=["updated_at"], name="farm_updated_idx")]

    def __str__(self) -> str:
        return self.name

    def live_children(self) -> list[SyncableModel]:
        return list(self.plots.all())

    @property
    def total_area_ha(self) -> Decimal:
        return sum((p.area_ha for p in self.plots.all()), Decimal("0"))


class Plot(SyncableModel, TimeStampedModel):
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name="plots")
    name = models.CharField("nome", max_length=80)
    area_ha = models.DecimalField("área (ha)", max_digits=10, decimal_places=3)
    irrigation = models.CharField("rega", max_length=16, choices=Irrigation.choices(), default=Irrigation.RAINFED.value)
    soil_type = models.CharField("tipo de solo", max_length=64, blank=True)
    geometry = models.JSONField("geometria (GeoJSON Polygon)", null=True, blank=True)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "parcela"
        indexes = [models.Index(fields=["updated_at"], name="plot_updated_idx")]
        constraints = [
            models.CheckConstraint(condition=models.Q(area_ha__gt=0), name="plot_area_positive"),
            models.CheckConstraint(
                condition=models.Q(irrigation__in=Irrigation.values()), name="plot_irrigation_valid"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.farm} · {self.name}"

    def live_children(self) -> list[SyncableModel]:
        return list(self.seasons.all())

    @property
    def owner_id(self):
        return self.farm.owner_id
