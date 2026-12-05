from drf_spectacular.utils import extend_schema
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.accounts.domain.enums import AccountType
from apps.diagnosis.application import services
from apps.diagnosis.domain.enums import DiagnosisStatus
from apps.diagnosis.infrastructure.django.models import Diagnosis, Pest

from .serializers import DiagnosisSerializer, PestSerializer, ReviewSerializer, SubmitDiagnosisSerializer


class IsAgronomist(permissions.BasePermission):
    """PRD-04.4: só técnicos agrónomos ou equipa."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user.is_authenticated and (user.is_staff or user.account_type == AccountType.AGRONOMIST))


class PestViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Pest.objects.prefetch_related("treatments", "crops")
    serializer_class = PestSerializer
    permission_classes = [permissions.AllowAny]
    filterset_fields = ("kind", "crops")
    search_fields = ("name", "scientific_name", "symptoms")
    lookup_field = "code"


class DiagnosisViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = DiagnosisSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filterset_fields = ("status", "crop", "season")

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return Diagnosis.objects.none()
        qs = Diagnosis.objects.select_related("predicted_pest", "final_pest")
        if self.action in {"review", "review_queue"}:
            return qs
        return qs.filter(owner=self.request.user)

    @extend_schema(request=SubmitDiagnosisSerializer, responses={201: DiagnosisSerializer})
    def create(self, request):
        payload = SubmitDiagnosisSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        diagnosis = services.submit_diagnosis(owner=request.user, **payload.validated_data)
        return Response(self.get_serializer(diagnosis).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"], url_path="review-queue", permission_classes=[IsAgronomist])
    def review_queue(self, request):
        """Fila de diagnósticos à espera de técnico, mais antigos primeiro."""
        qs = self.get_queryset().filter(status=DiagnosisStatus.PENDING_REVIEW.value).order_by("created_at")
        page = self.paginate_queryset(qs)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)

    @extend_schema(request=ReviewSerializer, responses={200: DiagnosisSerializer})
    @action(detail=True, methods=["post"], permission_classes=[IsAgronomist])
    def review(self, request, pk=None):
        payload = ReviewSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        diagnosis = services.review(
            self.get_object(),
            reviewer=request.user,
            pest=payload.validated_data["pest"],
            notes=payload.validated_data.get("notes", ""),
        )
        return Response(self.get_serializer(diagnosis).data)
