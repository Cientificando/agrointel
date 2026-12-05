from django.conf import settings
from django.db import models

from apps.core.infrastructure.django.models import TimeStampedModel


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
