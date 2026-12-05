from django.contrib import admin

from .models import AccessLog, PartnerApiKey


@admin.register(PartnerApiKey)
class PartnerApiKeyAdmin(admin.ModelAdmin):
    list_display = ("organization", "name", "prefix", "scopes", "is_active", "last_used_at")
    readonly_fields = ("prefix", "key_hash", "last_used_at")
    list_filter = ("is_active",)


@admin.register(AccessLog)
class AccessLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "organization", "farmer", "resource", "allowed")
    list_filter = ("allowed", "resource")
