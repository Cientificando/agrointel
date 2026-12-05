from django.contrib import admin

from .models import Entitlement, Plan, Subscription


class EntitlementInline(admin.TabularInline):
    model = Entitlement
    extra = 0


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "price_kz", "period_days", "is_active", "notes")
    list_editable = ("price_kz", "is_active")
    inlines = [EntitlementInline]


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("user", "plan", "status", "starts_at", "ends_at")
    list_filter = ("status", "plan")
