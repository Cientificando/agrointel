from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.interfaces.api.permissions import IsOwner
from apps.seasons.application import services
from apps.seasons.infrastructure.django.models import Activity, Season

from .serializers import (
    ActivitySerializer,
    HarvestSerializer,
    MarkLostSerializer,
    RecordHarvestSerializer,
    SeasonSerializer,
)


class SeasonViewSet(viewsets.ModelViewSet):
    serializer_class = SeasonSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwner]
    filterset_fields = ("status", "crop", "plot")

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return Season.objects.none()
        return Season.objects.filter(plot__farm__owner=self.request.user).select_related("plot__farm", "crop")

    def perform_create(self, serializer):
        data = dict(serializer.validated_data)
        plot = data.pop("plot")
        serializer.instance = services.create_season(user=self.request.user, plot=plot, **data)

    def perform_destroy(self, instance):
        instance.soft_delete()  # PRD-15.4: a eliminação propaga-se na sincronização

    def perform_update(self, serializer):
        data = dict(serializer.validated_data)
        data.pop("plot", None)  # mudar de parcela não é permitido
        serializer.instance = services.update_season(serializer.instance, **data)

    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    @action(detail=True, methods=["get"])
    def metrics(self, request, pk=None):
        """PRD-03.7: produtividade, custo por hectare, custo por kg e taxa de perdas."""
        return Response(services.season_metrics(self.get_object()).as_dict())

    @extend_schema(request=RecordHarvestSerializer, responses={201: HarvestSerializer})
    @action(detail=True, methods=["post"])
    def harvest(self, request, pk=None):
        season = self.get_object()
        payload = RecordHarvestSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        data = dict(payload.validated_data)
        close = data.pop("close")
        harvest = services.record_harvest(season, close=close, **data)
        return Response(HarvestSerializer(harvest).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=MarkLostSerializer, responses={200: SeasonSerializer})
    @action(detail=True, methods=["post"], url_path="mark-lost")
    def mark_lost(self, request, pk=None):
        payload = MarkLostSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        season = services.mark_lost(self.get_object(), reason=payload.validated_data.get("reason", ""))
        return Response(self.get_serializer(season).data)


class ActivityViewSet(viewsets.ModelViewSet):
    serializer_class = ActivitySerializer
    permission_classes = [permissions.IsAuthenticated, IsOwner]
    filterset_fields = ("season", "kind")

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return Activity.objects.none()
        return Activity.objects.filter(season__plot__farm__owner=self.request.user).select_related("season__plot__farm")

    def perform_destroy(self, instance):
        instance.soft_delete()  # PRD-15.4: a eliminação propaga-se na sincronização

    def perform_create(self, serializer):
        data = dict(serializer.validated_data)
        season = data.pop("season")
        serializer.instance = services.add_activity(season=season, **data)
