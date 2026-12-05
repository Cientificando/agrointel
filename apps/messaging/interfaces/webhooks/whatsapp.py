"""Webhook da API Cloud do WhatsApp (F1.9, PRD-17.1)."""

import hmac
import json

from django.conf import settings
from django.http import HttpResponse
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.messaging.application import bot as bot_service
from apps.messaging.domain import bot


@extend_schema(exclude=True)
class WhatsAppWebhookView(APIView):
    authentication_classes: list = []
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "webhook"

    def get(self, request):
        """Verificação da subscrição: devolve `hub.challenge` se o token coincidir."""
        mode = request.query_params.get("hub.mode")
        token = request.query_params.get("hub.verify_token", "")
        expected = settings.WHATSAPP_VERIFY_TOKEN
        if mode == "subscribe" and expected and hmac.compare_digest(token, expected):
            return HttpResponse(request.query_params.get("hub.challenge", ""), content_type="text/plain")
        return Response(
            {"detail": "Token de verificação inválido.", "code": "forbidden"}, status=status.HTTP_403_FORBIDDEN
        )

    def post(self, request):
        body = request.body
        if not bot.valid_signature(body, request.headers.get("X-Hub-Signature-256", ""), settings.WHATSAPP_APP_SECRET):
            return Response(
                {"detail": "Assinatura inválida.", "code": "invalid_signature"}, status=status.HTTP_403_FORBIDDEN
            )
        try:
            payload = json.loads(body or b"{}")
        except ValueError:
            return Response({"detail": "JSON inválido.", "code": "invalid_json"}, status=status.HTTP_400_BAD_REQUEST)
        received = [m for m in bot.extract_messages(payload) if bot_service.receive(m) is not None]
        return Response({"received": len(received)})
