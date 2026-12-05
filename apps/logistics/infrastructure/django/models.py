from django.conf import settings
from django.db import models

from apps.core.infrastructure.django.models import TimeStampedModel
from apps.logistics.domain.enums import FreightStatus, ProposalStatus


class Carrier(TimeStampedModel):
    """Perfil de uma conta transportador."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="carrier")
    vehicle = models.CharField("veículo", max_length=120)
    capacity_kg = models.DecimalField("capacidade (kg)", max_digits=10, decimal_places=2)
    provinces = models.ManyToManyField("geo.Province", blank=True, related_name="+", verbose_name="províncias servidas")

    class Meta(TimeStampedModel.Meta):
        verbose_name = "transportador"
        verbose_name_plural = "transportadores"
        constraints = [models.CheckConstraint(condition=models.Q(capacity_kg__gt=0), name="carrier_capacity_positive")]

    @property
    def owner_id(self):
        return self.user_id


class FreightRequest(TimeStampedModel):
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="freight_requests")
    origin_province = models.ForeignKey("geo.Province", on_delete=models.PROTECT, related_name="+")
    origin_municipality = models.ForeignKey(
        "geo.Municipality", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    destination_province = models.ForeignKey("geo.Province", on_delete=models.PROTECT, related_name="+")
    destination_municipality = models.ForeignKey(
        "geo.Municipality", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    cargo_description = models.CharField("carga", max_length=200)
    cargo_kg = models.DecimalField("peso (kg)", max_digits=12, decimal_places=2)
    window_start = models.DateField("janela: de")
    window_end = models.DateField("janela: até")
    status = models.CharField(
        "estado", max_length=16, choices=FreightStatus.choices(), default=FreightStatus.OPEN.value
    )
    order = models.ForeignKey(
        "marketplace.Order", on_delete=models.SET_NULL, null=True, blank=True, related_name="freight_requests"
    )

    class Meta(TimeStampedModel.Meta):
        verbose_name = "pedido de frete"
        verbose_name_plural = "pedidos de frete"
        constraints = [
            models.CheckConstraint(condition=models.Q(status__in=FreightStatus.values()), name="freight_status_valid"),
            models.CheckConstraint(condition=models.Q(cargo_kg__gt=0), name="freight_cargo_positive"),
            models.CheckConstraint(condition=models.Q(window_end__gte=models.F("window_start")), name="freight_window"),
        ]

    @property
    def owner_id(self):
        return self.requester_id


class FreightProposal(TimeStampedModel):
    request = models.ForeignKey(FreightRequest, on_delete=models.CASCADE, related_name="proposals")
    carrier = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="freight_proposals")
    price_kz = models.DecimalField("preço (Kz)", max_digits=14, decimal_places=2)
    message = models.CharField("mensagem", max_length=300, blank=True)
    status = models.CharField(
        "estado", max_length=16, choices=ProposalStatus.choices(), default=ProposalStatus.PENDING.value
    )

    class Meta(TimeStampedModel.Meta):
        verbose_name = "proposta de frete"
        verbose_name_plural = "propostas de frete"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=ProposalStatus.values()), name="freight_proposal_status_valid"
            ),
            models.CheckConstraint(condition=models.Q(price_kz__gt=0), name="freight_price_positive"),
            models.UniqueConstraint(fields=["request", "carrier"], name="one_proposal_per_carrier"),
        ]
