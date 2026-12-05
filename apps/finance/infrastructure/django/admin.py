from django.contrib import admin

from .models import AccessLog, LoanApplication, PartnerApiKey


@admin.register(PartnerApiKey)
class PartnerApiKeyAdmin(admin.ModelAdmin):
    list_display = ("organization", "name", "prefix", "scopes", "is_active", "last_used_at")
    readonly_fields = ("prefix", "key_hash", "last_used_at")
    list_filter = ("is_active",)


@admin.register(AccessLog)
class AccessLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "organization", "farmer", "resource", "allowed")
    list_filter = ("allowed", "resource")


@admin.register(LoanApplication)
class LoanApplicationAdmin(admin.ModelAdmin):
    """Só leitura: a decisão é da instituição parceira, pela API (PRD-19.5)."""

    list_display = ("farmer", "partner", "amount_kz", "status", "created_at", "decided_at")
    list_filter = ("status", "partner")
    readonly_fields = (
        "farmer",
        "partner",
        "amount_kz",
        "purpose",
        "status",
        "decision_reason",
        "decided_at",
        "decided_by_key",
    )

    def has_add_permission(self, request) -> bool:
        return False
