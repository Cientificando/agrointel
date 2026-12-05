from django.contrib import admin

from .models import Diagnosis, Pest, Treatment


class TreatmentInline(admin.StackedInline):
    model = Treatment
    extra = 0


@admin.register(Pest)
class PestAdmin(admin.ModelAdmin):
    list_display = ("name", "scientific_name", "kind")
    list_filter = ("kind", "crops")
    search_fields = ("name", "scientific_name")
    filter_horizontal = ("crops",)
    inlines = [TreatmentInline]


@admin.register(Diagnosis)
class DiagnosisAdmin(admin.ModelAdmin):
    list_display = ("id", "owner", "crop", "predicted_pest", "confidence", "status", "created_at")
    list_filter = ("status", "crop")
    readonly_fields = ("confidence", "model_version", "predicted_pest")
