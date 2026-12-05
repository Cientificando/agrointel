from rest_framework import permissions, viewsets

from apps.core.interfaces.api.permissions import IsOwner
from apps.farms.application import services
from apps.farms.infrastructure.django.models import Crop, Farm, Plot

from .serializers import CropSerializer, FarmSerializer, PlotSerializer


class CropViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Crop.objects.all()
    serializer_class = CropSerializer
    permission_classes = [permissions.AllowAny]
    filterset_fields = ("category",)
    search_fields = ("name", "scientific_name")
    pagination_class = None


class FarmViewSet(viewsets.ModelViewSet):
    serializer_class = FarmSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwner]
    filterset_fields = ("province",)
    search_fields = ("name",)

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return Farm.objects.none()
        return Farm.objects.filter(owner=self.request.user).prefetch_related("plots")

    def perform_create(self, serializer):
        serializer.instance = services.create_farm(owner=self.request.user, **serializer.validated_data)

    def perform_destroy(self, instance):
        instance.soft_delete()  # PRD-15.4: a eliminação propaga-se na sincronização

    def perform_update(self, serializer):
        serializer.instance = services.update_farm(serializer.instance, **serializer.validated_data)


class PlotViewSet(viewsets.ModelViewSet):
    serializer_class = PlotSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwner]
    filterset_fields = ("farm", "irrigation")

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return Plot.objects.none()
        return Plot.objects.filter(farm__owner=self.request.user).select_related("farm")

    def perform_create(self, serializer):
        data = dict(serializer.validated_data)
        farm = data.pop("farm")
        serializer.instance = services.save_plot(farm=farm, user=self.request.user, **data)

    def perform_destroy(self, instance):
        instance.soft_delete()  # PRD-15.4: a eliminação propaga-se na sincronização

    def perform_update(self, serializer):
        data = dict(serializer.validated_data)
        farm = data.pop("farm", serializer.instance.farm)
        serializer.instance = services.save_plot(farm=farm, user=self.request.user, plot=serializer.instance, **data)
