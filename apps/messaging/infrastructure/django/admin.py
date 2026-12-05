from django.contrib import admin

from .models import Notification, NotificationPreference


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("recipient", "channel", "template", "status", "attempts", "created_at", "read_at")
    list_filter = ("channel", "status", "template")
    search_fields = ("recipient__phone", "body")
    readonly_fields = ("provider_message_id", "last_error", "sent_at", "read_at")


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = ("user", "whatsapp_enabled", "sms_enabled")
