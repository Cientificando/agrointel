from django.contrib.auth.models import AnonymousUser
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import BasePermission

from apps.finance.application import services
from apps.finance.infrastructure.django.models import PartnerApiKey


class PartnerKeyAuthentication(BaseAuthentication):
    """`X-Api-Key: agk_<prefixo>_<segredo>` (ADR-016)."""

    def authenticate(self, request):
        raw = request.headers.get("X-Api-Key")
        if not raw:
            return None
        key = services.authenticate_key(raw)
        if key is None:
            raise AuthenticationFailed("Chave de API inválida.")
        return AnonymousUser(), key

    def authenticate_header(self, request) -> str:
        return "X-Api-Key"


class PartnerKeyScheme(OpenApiAuthenticationExtension):
    target_class = "apps.finance.interfaces.api.authentication.PartnerKeyAuthentication"
    name = "PartnerApiKey"

    def get_security_definition(self, auto_schema):
        return {"type": "apiKey", "in": "header", "name": "X-Api-Key"}


def scope_required(scope: str) -> type[BasePermission]:
    class HasScope(BasePermission):
        def has_permission(self, request, view) -> bool:
            key = request.auth
            return isinstance(key, PartnerApiKey) and scope in (key.scopes or [])

    HasScope.__name__ = f"HasScope_{scope}"
    return HasScope
