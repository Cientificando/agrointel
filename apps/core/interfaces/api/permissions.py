from rest_framework.exceptions import NotFound
from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsOwner(BasePermission):
    """Acesso apenas ao dono. O objeto expõe `owner_id` (campo ou propriedade)."""

    def has_object_permission(self, request, view, obj) -> bool:
        return getattr(obj, "owner_id", None) == request.user.id


class IsOwnerOrReadOnly(BasePermission):
    def has_object_permission(self, request, view, obj) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return getattr(obj, "owner_id", None) == request.user.id


def flag_required(key: str) -> type[BasePermission]:
    """PRD-08.6: com a flag desligada o endpoint não existe (404), para qualquer utilizador.

    Deve ser a primeira permissão da lista, para responder 404 antes de 401/403.
    """

    class FlagRequired(BasePermission):
        def has_permission(self, request, view) -> bool:
            from apps.core.application.flags import is_enabled

            if not is_enabled(key):
                raise NotFound()
            return True

    FlagRequired.__name__ = f"FlagRequired_{key}"
    return FlagRequired
