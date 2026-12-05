from rest_framework import serializers

from apps.farms.infrastructure.django.models import Crop, Farm, Plot


class CropSerializer(serializers.ModelSerializer):
    class Meta:
        model = Crop
        fields = ("id", "code", "name", "scientific_name", "category", "typical_cycle_days")


class PlotSerializer(serializers.ModelSerializer):
    farm = serializers.PrimaryKeyRelatedField(queryset=Farm.objects.none())
    geometry = serializers.JSONField(required=False, allow_null=True)

    class Meta:
        model = Plot
        fields = ("id", "farm", "name", "area_ha", "irrigation", "soil_type", "geometry", "created_at")
        read_only_fields = ("id", "created_at")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request is not None and request.user.is_authenticated:
            # Só aceita explorações do próprio utilizador (RD-01).
            self.fields["farm"].queryset = Farm.objects.filter(owner=request.user)


class FarmSerializer(serializers.ModelSerializer):
    plots = PlotSerializer(many=True, read_only=True)
    total_area_ha = serializers.DecimalField(max_digits=12, decimal_places=3, read_only=True)
    location_warning = serializers.SerializerMethodField()

    class Meta:
        model = Farm
        fields = (
            "id",
            "name",
            "province",
            "municipality",
            "latitude",
            "longitude",
            "source",
            "total_area_ha",
            "plots",
            "location_warning",
            "created_at",
        )
        read_only_fields = ("id", "created_at")

    def get_location_warning(self, obj: Farm) -> str | None:
        """F1.2: sem coordenadas não há alertas meteorológicos."""
        if obj.latitude is None or obj.longitude is None:
            return "Adicione a localização da exploração para receber alertas de clima."
        return None
