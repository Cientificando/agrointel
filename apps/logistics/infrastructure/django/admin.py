from django.contrib import admin

from .models import Carrier, FreightProposal, FreightRequest


@admin.register(Carrier)
class CarrierAdmin(admin.ModelAdmin):
    list_display = ("user", "vehicle", "capacity_kg")


@admin.register(FreightRequest)
class FreightRequestAdmin(admin.ModelAdmin):
    list_display = (
        "cargo_description",
        "origin_province",
        "destination_province",
        "window_start",
        "window_end",
        "status",
    )
    list_filter = ("status", "origin_province", "destination_province")


@admin.register(FreightProposal)
class FreightProposalAdmin(admin.ModelAdmin):
    list_display = ("request", "carrier", "price_kz", "status")
