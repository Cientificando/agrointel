from django.contrib import admin

from .models import PaymentEvent, PaymentIntent


@admin.register(PaymentIntent)
class PaymentIntentAdmin(admin.ModelAdmin):
    list_display = ("id", "payer", "order", "amount_kz", "status", "provider", "created_at", "paid_at")
    list_filter = ("status", "provider")
    readonly_fields = ("provider_reference", "paid_amount_kz", "failure_reason", "paid_at")


@admin.register(PaymentEvent)
class PaymentEventAdmin(admin.ModelAdmin):
    list_display = ("provider", "event_id", "intent", "created_at")
