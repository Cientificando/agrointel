from drf_spectacular.utils import extend_schema
from rest_framework import generics, mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.domain import flags
from apps.core.interfaces.api.permissions import IsOwner, flag_required
from apps.logistics.application import services
from apps.logistics.infrastructure.django.models import Carrier, FreightProposal, FreightRequest

from .serializers import CarrierSerializer, FreightProposalSerializer, FreightRequestSerializer, RouteSerializer

FLAG = flag_required(flags.LOGISTICS)


class IsTransporter(permissions.BasePermission):
    def has_permission(self, request, view) -> bool:
        return bool(request.user.is_authenticated and request.user.account_type == "transporter")


class FreightRequestViewSet(
    mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    """Pedidos de frete do próprio utilizador; `open/` lista os abertos para transportadores."""

    serializer_class = FreightRequestSerializer
    permission_classes = [FLAG, permissions.IsAuthenticated, IsOwner]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return FreightRequest.objects.none()
        if self.action == "open":
            return services.open_requests()
        return FreightRequest.objects.filter(requester=self.request.user)

    def perform_create(self, serializer):
        serializer.instance = services.request_freight(requester=self.request.user, **serializer.validated_data)

    @action(detail=False, methods=["get"], permission_classes=[FLAG, IsTransporter])
    def open(self, request):
        page = self.paginate_queryset(self.get_queryset())
        return self.get_paginated_response(self.get_serializer(page, many=True).data)


class RoutesView(APIView):
    """PRD-21.1: pedidos abertos agrupados por rota (para transportadores)."""

    permission_classes = [FLAG, IsTransporter]

    @extend_schema(responses={200: RouteSerializer(many=True)})
    def get(self, request):
        return Response(RouteSerializer(services.routes(), many=True).data)


class FreightProposalViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = FreightProposalSerializer
    permission_classes = [FLAG, permissions.IsAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return FreightProposal.objects.none()
        return services.visible_proposals(self.request.user)

    def perform_create(self, serializer):
        data = dict(serializer.validated_data)
        serializer.instance = services.propose(carrier=self.request.user, request=data.pop("request"), **data)

    @extend_schema(request=None, responses={200: FreightProposalSerializer})
    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        proposal = services.accept(proposal=self.get_object(), by_user=request.user)
        return Response(self.get_serializer(proposal).data, status=status.HTTP_200_OK)


class CarrierProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = CarrierSerializer
    permission_classes = [FLAG, IsTransporter]

    def get_object(self):
        return Carrier.objects.filter(user=self.request.user).first() or Carrier(user=self.request.user)

    def perform_update(self, serializer):
        data = dict(serializer.validated_data)
        serializer.instance = services.save_carrier(user=self.request.user, **data)
