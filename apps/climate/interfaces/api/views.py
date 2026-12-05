from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import permissions, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.climate.application import services
from apps.climate.infrastructure.django.models import Alert
from apps.farms.infrastructure.django.models import Farm

from .serializers import AlertSerializer, ForecastQuerySerializer, ForecastSerializer


class AlertViewSet(viewsets.ReadOnlyModelViewSet):
    """Alertas dirigidos ao utilizador. Por omissão só os ainda válidos."""

    serializer_class = AlertSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ("severity",)

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return Alert.objects.none()
        qs = Alert.objects.filter(recipients=self.request.user).select_related("rule")
        if self.request.query_params.get("all") not in ("1", "true"):
            qs = qs.filter(valid_until__gte=timezone.now())
        return qs

    @extend_schema(parameters=[OpenApiParameter("all", bool, description="Incluir alertas expirados")])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class ForecastView(APIView):
    """Previsão para uma exploração própria (PRD-05.1, em cache)."""

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(parameters=[ForecastQuerySerializer], responses={200: ForecastSerializer})
    def get(self, request):
        query = ForecastQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        farm = get_object_or_404(Farm, pk=query.validated_data["farm"], owner=request.user)
        fc = services.forecast_for_farm(farm)
        data = {
            "latitude": fc.latitude,
            "longitude": fc.longitude,
            "precipitation_24h_mm": round(sum(h.precipitation_mm for h in fc.hourly[:24]), 1),
            "daily": [{"date": d, "max_c": t} for d, t in fc.daily_max_c],
            "hourly": [vars(h) for h in fc.hourly],
        }
        return Response(ForecastSerializer(data).data)
