from django.contrib import admin

from .models import FeatureFlag


@admin.register(FeatureFlag)
class FeatureFlagAdmin(admin.ModelAdmin):
    list_display = ("key", "is_active", "description", "updated_at")
    list_editable = ("is_active",)
    search_fields = ("key", "description")
