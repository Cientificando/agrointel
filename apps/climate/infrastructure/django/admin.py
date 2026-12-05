from django.contrib import admin

from .models import Alert, AlertRule, PestObservation


@admin.register(AlertRule)
class AlertRuleAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "kind", "severity", "is_active")
    list_filter = ("kind", "severity", "is_active")
    filter_horizontal = ("crops",)


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ("message", "rule", "severity", "province", "municipality", "created_at", "valid_until")
    list_filter = ("severity", "rule", "province")
    readonly_fields = ("data", "dedup_key")


@admin.register(PestObservation)
class PestObservationAdmin(admin.ModelAdmin):
    list_display = ("pest_name", "municipality", "province", "observed_at")
    list_filter = ("pest_code", "province")
