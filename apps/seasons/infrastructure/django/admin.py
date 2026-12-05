from django.contrib import admin

from .models import Activity, Harvest, Season


class ActivityInline(admin.TabularInline):
    model = Activity
    extra = 0


class HarvestInline(admin.TabularInline):
    model = Harvest
    extra = 0


@admin.register(Season)
class SeasonAdmin(admin.ModelAdmin):
    list_display = ("crop", "plot", "status", "planting_date", "expected_harvest_date")
    list_filter = ("status", "crop", "plot__farm__province")
    search_fields = ("plot__farm__name", "plot__farm__owner__full_name")
    inlines = [ActivityInline, HarvestInline]
