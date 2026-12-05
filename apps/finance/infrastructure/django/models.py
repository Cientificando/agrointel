from django.conf import settings
from django.db import models

from apps.core.infrastructure.django.models import TimeStampedModel
from apps.finance.domain.enums import ClaimStatus, LoanStatus, PolicyStatus


class PartnerApiKey(TimeStampedModel):
    """Chave de uma instituição parceira. Só o hash é guardado (ADR-016)."""

    organization = models.ForeignKey("accounts.Organization", on_delete=models.CASCADE, related_name="api_keys")
    name = models.CharField("nome", max_length=80)
    prefix = models.CharField("prefixo", max_length=16, unique=True)
    key_hash = models.CharField("hash da chave", max_length=64, unique=True)
    scopes = models.JSONField("escopos", default=list)
    is_active = models.BooleanField("ativa", default=True)
    last_used_at = models.DateTimeField("último uso", null=True, blank=True)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "chave de API de parceiro"
        verbose_name_plural = "chaves de API de parceiros"

    def __str__(self) -> str:
        return f"{self.organization} · {self.name} ({self.prefix})"

    @property
    def is_authenticated(self) -> bool:  # permite usar a chave como `request.auth`
        return True


class AccessLog(TimeStampedModel):
    """Registo de cada acesso de um parceiro a dados de um produtor (PRD-19.4, AG-05 §3)."""

    organization = models.ForeignKey("accounts.Organization", on_delete=models.CASCADE, related_name="+")
    api_key = models.ForeignKey(PartnerApiKey, on_delete=models.SET_NULL, null=True, related_name="access_logs")
    farmer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="partner_accesses")
    resource = models.CharField("recurso", max_length=64)
    allowed = models.BooleanField("permitido")

    class Meta(TimeStampedModel.Meta):
        verbose_name = "acesso de parceiro"
        verbose_name_plural = "acessos de parceiros"


class LoanApplication(TimeStampedModel):
    """Pedido de crédito a um parceiro licenciado (PRD-19.5). A AgroIntel não decide."""

    farmer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="loan_applications")
    partner = models.ForeignKey("accounts.Organization", on_delete=models.PROTECT, related_name="loan_applications")
    amount_kz = models.DecimalField("valor pedido (Kz)", max_digits=16, decimal_places=2)
    purpose = models.CharField("finalidade", max_length=255)
    status = models.CharField("estado", max_length=16, choices=LoanStatus.choices(), default=LoanStatus.SUBMITTED.value)
    decision_reason = models.CharField("motivo da decisão", max_length=500, blank=True)
    decided_at = models.DateTimeField("decidido em", null=True, blank=True)
    decided_by_key = models.ForeignKey(
        PartnerApiKey, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta(TimeStampedModel.Meta):
        verbose_name = "pedido de crédito"
        verbose_name_plural = "pedidos de crédito"
        constraints = [
            models.CheckConstraint(condition=models.Q(status__in=LoanStatus.values()), name="loan_status_valid"),
            models.CheckConstraint(condition=models.Q(amount_kz__gt=0), name="loan_amount_positive"),
        ]

    @property
    def owner_id(self):
        return self.farmer_id


class InsuranceProduct(TimeStampedModel):
    """Seguro paramétrico definido pelo parceiro segurador (F3.3). A AgroIntel não define os termos."""

    partner = models.ForeignKey("accounts.Organization", on_delete=models.PROTECT, related_name="insurance_products")
    name = models.CharField("nome", max_length=120)
    crop = models.ForeignKey("farms.Crop", on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    window_days = models.PositiveIntegerField("janela (dias)")
    expected_rain_mm = models.DecimalField("chuva de referência na janela (mm)", max_digits=8, decimal_places=2)
    deficit_trigger_pct = models.DecimalField("défice que dispara (%)", max_digits=5, decimal_places=2)
    payout_pct = models.DecimalField("indemnização (% do valor seguro)", max_digits=5, decimal_places=2)
    premium_rate_pct = models.DecimalField("taxa de prémio (%)", max_digits=5, decimal_places=2)
    is_active = models.BooleanField("disponível", default=True)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "produto de seguro"
        verbose_name_plural = "produtos de seguro"
        constraints = [
            models.CheckConstraint(condition=models.Q(window_days__gt=0), name="insurance_window_positive"),
            models.CheckConstraint(condition=models.Q(expected_rain_mm__gt=0), name="insurance_rain_positive"),
            models.CheckConstraint(
                condition=models.Q(deficit_trigger_pct__gt=0, deficit_trigger_pct__lte=100)
                & models.Q(payout_pct__gt=0, payout_pct__lte=100)
                & models.Q(premium_rate_pct__gt=0, premium_rate_pct__lte=100),
                name="insurance_pct_range",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class InsurancePolicy(TimeStampedModel):
    farmer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="insurance_policies")
    product = models.ForeignKey(InsuranceProduct, on_delete=models.PROTECT, related_name="policies")
    farm = models.ForeignKey("farms.Farm", on_delete=models.PROTECT, related_name="+")
    insured_amount_kz = models.DecimalField("valor seguro (Kz)", max_digits=16, decimal_places=2)
    premium_kz = models.DecimalField("prémio (Kz)", max_digits=16, decimal_places=2)
    start_date = models.DateField("início")
    end_date = models.DateField("fim")
    status = models.CharField(
        "estado", max_length=16, choices=PolicyStatus.choices(), default=PolicyStatus.ACTIVE.value
    )

    class Meta(TimeStampedModel.Meta):
        verbose_name = "apólice"
        constraints = [
            models.CheckConstraint(condition=models.Q(status__in=PolicyStatus.values()), name="policy_status_valid"),
            models.CheckConstraint(condition=models.Q(insured_amount_kz__gt=0), name="policy_amount_positive"),
            models.CheckConstraint(condition=models.Q(end_date__gte=models.F("start_date")), name="policy_dates"),
        ]

    @property
    def owner_id(self):
        return self.farmer_id


class InsuranceClaim(TimeStampedModel):
    """Pedido de indemnização criado pelo gatilho; o parceiro decide (PRD-20.1)."""

    policy = models.OneToOneField(InsurancePolicy, on_delete=models.CASCADE, related_name="claim")
    data = models.JSONField("dados do gatilho")
    payout_kz = models.DecimalField("indemnização calculada (Kz)", max_digits=16, decimal_places=2)
    status = models.CharField("estado", max_length=16, choices=ClaimStatus.choices(), default=ClaimStatus.PENDING.value)
    decision_reason = models.CharField("motivo da decisão", max_length=500, blank=True)
    decided_at = models.DateTimeField("decidido em", null=True, blank=True)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "pedido de indemnização"
        verbose_name_plural = "pedidos de indemnização"
        constraints = [
            models.CheckConstraint(condition=models.Q(status__in=ClaimStatus.values()), name="claim_status_valid")
        ]
