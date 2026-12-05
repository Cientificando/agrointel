from rest_framework import serializers

from apps.diagnosis.domain.rules import treatments_visible
from apps.diagnosis.infrastructure.django.models import Diagnosis, Pest, Treatment
from apps.farms.infrastructure.django.models import Crop
from apps.seasons.infrastructure.django.models import Season


class TreatmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Treatment
        fields = ("id", "title", "instructions", "is_chemical", "safety_notes", "validated_by")


class PestSerializer(serializers.ModelSerializer):
    treatments = TreatmentSerializer(many=True, read_only=True)

    class Meta:
        model = Pest
        fields = ("id", "code", "name", "scientific_name", "kind", "crops", "symptoms", "treatments")


class PestSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Pest
        fields = ("code", "name", "scientific_name", "kind")


class DiagnosisSerializer(serializers.ModelSerializer):
    pest = PestSummarySerializer(read_only=True)
    treatments = serializers.SerializerMethodField()

    class Meta:
        model = Diagnosis
        fields = (
            "id",
            "season",
            "crop",
            "image",
            "status",
            "confidence",
            "model_version",
            "pest",
            "treatments",
            "reviewer_notes",
            "source",
            "created_at",
        )
        read_only_fields = fields

    def get_treatments(self, obj: Diagnosis) -> list:
        if not treatments_visible(obj.status) or obj.pest is None:
            return []
        return list(TreatmentSerializer(obj.pest.treatments.all(), many=True).data)


class SubmitDiagnosisSerializer(serializers.Serializer):
    image = serializers.ImageField()
    crop = serializers.SlugRelatedField(slug_field="code", queryset=Crop.objects.all(), required=False)
    season = serializers.PrimaryKeyRelatedField(queryset=Season.objects.all(), required=False)


class ReviewSerializer(serializers.Serializer):
    pest = serializers.SlugRelatedField(slug_field="code", queryset=Pest.objects.all())
    notes = serializers.CharField(required=False, allow_blank=True)
