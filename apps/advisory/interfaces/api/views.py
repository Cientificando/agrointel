from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, viewsets
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.advisory.application import services
from apps.advisory.infrastructure.django.models import Conversation
from apps.core.interfaces.api.permissions import IsOwner

from .serializers import (
    AskResultSerializer,
    AskSerializer,
    ConversationSerializer,
    ConversationSummarySerializer,
    MessageSerializer,
)


class AskView(APIView):
    """PRD-13.1: pergunta ao assistente; a resposta traz as fontes ou recusa."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "assistant"

    @extend_schema(request=AskSerializer, responses={200: AskResultSerializer})
    def post(self, request):
        payload = AskSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        conversation = None
        if "conversation" in payload.validated_data:
            conversation = get_object_or_404(Conversation, pk=payload.validated_data["conversation"], user=request.user)
        reply = services.ask(user=request.user, question=payload.validated_data["question"], conversation=conversation)
        return Response({"conversation": reply.conversation_id, "answer": MessageSerializer(reply).data})


class ConversationViewSet(viewsets.ReadOnlyModelViewSet):
    """PRD-13.3: histórico do próprio utilizador."""

    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return Conversation.objects.none()
        return Conversation.objects.filter(user=self.request.user).prefetch_related("messages")

    def get_serializer_class(self):
        return ConversationSummarySerializer if self.action == "list" else ConversationSerializer
