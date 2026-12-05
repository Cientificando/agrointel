from django.http import Http404
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core.application.flags import is_enabled
from apps.core.domain import flags
from apps.payments.application import services
from apps.payments.domain.ports import InvalidSignature, NotConfigured
from apps.payments.infrastructure.providers import get_payment_provider


@extend_schema(exclude=True)
class PaymentWebhookView(APIView):
    """Confirmação do fornecedor (PRD-09.2): assinatura obrigatória, idempotente por evento."""

    authentication_classes: list = []
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "webhook"

    def post(self, request, provider: str):
        if not is_enabled(flags.PAYMENTS):
            raise Http404
        try:
            gateway = get_payment_provider(provider)
            intent = services.handle_webhook(provider=gateway, body=request.body, headers=dict(request.headers))
        except InvalidSignature:
            return Response(
                {"detail": "Assinatura inválida.", "code": "invalid_signature"}, status=status.HTTP_403_FORBIDDEN
            )
        except NotConfigured:
            return Response(
                {"detail": "Fornecedor não configurado.", "code": "provider_not_configured"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response({"received": True, "status": intent.status if intent else None})
