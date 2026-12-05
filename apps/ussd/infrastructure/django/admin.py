from django.contrib import admin

from .models import UssdSession


@admin.register(UssdSession)
class UssdSessionAdmin(admin.ModelAdmin):
    list_display = ("session_id", "phone", "last_text", "harvest", "created_at")
