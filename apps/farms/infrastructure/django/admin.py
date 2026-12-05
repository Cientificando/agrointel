from django.contrib import admin

from .models import Crop, Farm, Plot


@admin.register(Crop)
class CropAdmin(admin.ModelAdmin):
    list_display = ("name", "scientific_name", "category", "typical_cycle_days")
    list_filter = ("category",)
    search_fields = ("name", "scientific_name")


class PlotInline(admin.TabularInline):
    model = Plot
    extra = 0
    fields = ("name", "area_ha", "irrigation", "soil_type")


@admin.register(Farm)
class FarmAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "province", "municipality", "source", "created_at")
    list_filter = ("province", "source")
    search_fields = ("name", "owner__full_name", "owner__phone")
    inlines = [PlotInline]
