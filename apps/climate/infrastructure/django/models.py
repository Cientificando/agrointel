from django.conf import settings
from django.db import models

from apps.climate.domain.enums import AlertSeverity, RuleKind
from apps.core.infrastructure.django.models import TimeStampedModel


class AlertRule(TimeStampedModel):
    """Regra explícita e auditável (ADR-008), configurável no painel."""

    code = models.SlugField("código", max_length=48, unique=True)
    name = models.CharField("nome", max_length=120)
    kind = models.CharField("tipo", max_length=16, choices=RuleKind.choices())
    severity = models.CharField(
        "severidade", max_length=16, choices=AlertSeverity.choices(), default=AlertSeverity.WARNING.value
    )
    params = models.JSONField("parâmetros", default=dict, blank=True)
    message = models.CharField("mensagem ao produtor", max_length=255)
    crops = models.ManyToManyField(
        "farms.Crop", blank=True, related_name="+", help_text="Vazio = aplica-se a todas as culturas."
    )
    is_active = models.BooleanField("ativa", default=True)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "regra de alerta"
        verbose_name_plural = "regras de alerta"
        ordering = ("code",)
        constraints = [
            models.CheckConstraint(condition=models.Q(kind__in=RuleKind.values()), name="alert_rule_kind_valid"),
            models.CheckConstraint(
                condition=models.Q(severity__in=AlertSeverity.values()), name="alert_rule_severity_valid"
            ),
        ]

    def __str__(self) -> str:
        return self.name


class Alert(TimeStampedModel):
    """Alerta gerado por uma regra, com os dados de origem (AG-04 §3)."""

    rule = models.ForeignKey(AlertRule, on_delete=models.PROTECT, related_name="alerts")
    severity = models.CharField("severidade", max_length=16, choices=AlertSeverity.choices())
    message = models.CharField("mensagem", max_length=255)
    data = models.JSONField("dados de origem", default=dict)
    province = models.ForeignKey("geo.Province", on_delete=models.PROTECT, verbose_name="província")
    municipality = models.ForeignKey("geo.Municipality", on_delete=models.SET_NULL, null=True, blank=True)
    farm = models.ForeignKey("farms.Farm", on_delete=models.CASCADE, null=True, blank=True, related_name="alerts")
    pest_code = models.CharField("praga", max_length=48, blank=True)
    dedup_key = models.CharField("chave de deduplicação", max_length=160, unique=True)
    valid_until = models.DateTimeField("válido até")
    recipients = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="alerts", blank=True)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "alerta"
        constraints = [
            models.CheckConstraint(condition=models.Q(severity__in=AlertSeverity.values()), name="alert_severity_valid")
        ]

    def __str__(self) -> str:
        return self.message


class PestObservation(TimeStampedModel):
    """Diagnóstico revisto por técnico, recebido por evento (base da pressão de praga, PRD-05.4)."""

    diagnosis_id = models.UUIDField("diagnóstico", unique=True)
    pest_code = models.CharField("praga", max_length=48)
    pest_name = models.CharField("nome da praga", max_length=120)
    province = models.ForeignKey("geo.Province", on_delete=models.SET_NULL, null=True, blank=True)
    municipality = models.ForeignKey("geo.Municipality", on_delete=models.SET_NULL, null=True, blank=True)
    observed_at = models.DateTimeField("observado em")

    class Meta(TimeStampedModel.Meta):
        verbose_name = "observação de praga"
        verbose_name_plural = "observações de praga"
        indexes = [models.Index(fields=["pest_code", "municipality", "observed_at"])]
