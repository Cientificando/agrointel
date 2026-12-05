from rest_framework.exceptions import APIException
from rest_framework.permissions import BasePermission


class PaymentRequired(APIException):
    status_code = 402
    default_detail = "Esta funcionalidade faz parte de um plano pago."
    default_code = "subscription_required"


def entitlement_required(feature: str) -> type[BasePermission]:
    """PRD-11.2: sem subscrição ativa devolve 402."""

    class EntitlementRequired(BasePermission):
        def has_permission(self, request, view) -> bool:
            from apps.subscriptions.application.services import has_entitlement

            if request.user.is_authenticated and not has_entitlement(request.user, feature):
                raise PaymentRequired()
            return True

    EntitlementRequired.__name__ = f"EntitlementRequired_{feature}"
    return EntitlementRequired
