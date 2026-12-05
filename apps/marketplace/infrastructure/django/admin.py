from django.contrib import admin

from .models import Listing, Offer, Order


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "status", "owner", "province", "quantity", "unit", "price_kz")
    list_filter = ("kind", "status", "province")
    search_fields = ("title", "owner__full_name")


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ("listing", "author", "quantity", "price_kz", "status", "created_at")
    list_filter = ("status",)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "seller", "buyer", "quantity", "unit", "unit_price_kz", "status")
    list_filter = ("status",)
