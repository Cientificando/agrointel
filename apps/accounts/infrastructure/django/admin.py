from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Consent, Membership, Organization, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ("full_name",)
    list_display = ("full_name", "phone", "account_type", "province", "is_active")
    list_filter = ("account_type", "province", "is_active", "is_staff")
    search_fields = ("full_name", "phone", "email")
    fieldsets = (
        (None, {"fields": ("phone", "password")}),
        ("Perfil", {"fields": ("full_name", "email", "account_type", "province", "preferred_language")}),
        ("Permissões", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Datas", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("phone", "full_name", "account_type", "password1", "password2"),
            },
        ),
    )


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0
    autocomplete_fields = ("user",)


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "province", "nif")
    list_filter = ("kind", "province")
    search_fields = ("name", "nif")
    inlines = [MembershipInline]


@admin.register(Consent)
class ConsentAdmin(admin.ModelAdmin):
    list_display = ("user", "scope", "granted_to", "created_at", "revoked_at")
    list_filter = ("scope",)
