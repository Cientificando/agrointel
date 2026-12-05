from django.contrib import admin

from .models import PricePoint


@admin.register(PricePoint)
class PricePointAdmin(admin.ModelAdmin):
    list_display = ("crop", "province", "market", "price_kz", "unit", "observed_on", "source")
    list_filter = ("crop", "province", "source")
    date_hierarchy = "observed_on"
