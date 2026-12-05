from django.contrib import admin

from .models import SyncOperation


@admin.register(SyncOperation)
class SyncOperationAdmin(admin.ModelAdmin):
    list_display = ("user", "entity", "action", "status", "created_at")
    list_filter = ("entity", "action", "status")
    readonly_fields = ("result",)
