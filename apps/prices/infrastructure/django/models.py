from django.conf import settings
from django.db import models

from apps.core.infrastructure.django.models import TimeStampedModel
from apps.marketplace.domain.enums import Unit
from apps.prices.domain.enums import PriceSource


class PricePoint(TimeStampedModel):
    """Preço observado de um produto num mercado e data (PRD-06.1)."""

    crop = models.ForeignKey("farms.Crop", on_delete=models.PROTECT, verbose_name="produto")
    province = models.ForeignKey("geo.Province", on_delete=models.PROTECT, verbose_name="província")
    market = models.CharField("mercado", max_length=120)
    price_kz = models.DecimalField("preço (Kz)", max_digits=14, decimal_places=2)
    unit = models.CharField("unidade", max_length=8, choices=Unit.choices(), default=Unit.KG.value)
    observed_on = models.DateField("data da observação")
    source = models.CharField("fonte", max_length=16, choices=PriceSource.choices())
    source_note = models.CharField("detalhe da fonte", max_length=200, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta(TimeStampedModel.Meta):
        verbose_name = "preço de referência"
        verbose_name_plural = "preços de referência"
        ordering = ("-observed_on",)
        indexes = [models.Index(fields=["crop", "province", "observed_on"])]
        constraints = [
            models.CheckConstraint(condition=models.Q(price_kz__gt=0), name="price_positive"),
            models.CheckConstraint(condition=models.Q(source__in=PriceSource.values()), name="price_source_valid"),
        ]
