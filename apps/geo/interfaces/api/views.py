from rest_framework import permissions, viewsets

from apps.geo.infrastructure.django.models import Municipality, Province

from .serializers import MunicipalitySerializer, ProvinceSerializer


class ProvinceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Province.objects.all()
    serializer_class = ProvinceSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None


class MunicipalityViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Municipality.objects.select_related("province")
    serializer_class = MunicipalitySerializer
    permission_classes = [permissions.AllowAny]
    filterset_fields = ("province",)
    search_fields = ("name",)
