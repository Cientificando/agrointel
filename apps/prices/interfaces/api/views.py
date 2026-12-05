from drf_spectacular.utils import extend_schema
from rest_framework import mixins, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.domain.enums import AccountType
from apps.prices.application import services
from apps.prices.infrastructure.django.models import PricePoint

from .serializers import PricePointSerializer, SummaryQuerySerializer, SummarySerializer


class CanRecordPrices(permissions.BasePermission):
    """Leitura para todos; registo só por agentes de campo e equipa."""

    def has_permission(self, request, view) -> bool:
        if request.method in permissions.SAFE_METHODS:
            return True
        user = request.user
        return bool(user.is_authenticated and (user.is_staff or user.account_type == AccountType.AGENT))


class PricePointViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = PricePoint.objects.select_related("crop", "province")
    serializer_class = PricePointSerializer
    permission_classes = [CanRecordPrices]
    filterset_fields = ("crop", "province", "source", "unit")

    def perform_create(self, serializer):
        serializer.instance = services.record_price(recorded_by=self.request.user, **serializer.validated_data)

    @extend_schema(parameters=[SummaryQuerySerializer], responses={200: SummarySerializer})
    @action(detail=False, methods=["get"])
    def summary(self, request):
        """PRD-06.2: mínimo, mediana e máximo nos últimos N dias."""
        query = SummaryQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        q = query.validated_data
        result = services.summary(crop_id=q["crop"], province_id=q.get("province"), unit=q["unit"], days=q["days"])
        return Response(SummarySerializer(result).data)
