from django.http import FileResponse
from django.urls import reverse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, permissions, serializers, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.domain.errors import DomainError
from apps.core.interfaces.api.permissions import IsOwner
from apps.sync.application import exports
from apps.sync.domain.enums import ExportStatus
from apps.sync.infrastructure.django.models import DataExport


class DataExportSerializer(serializers.ModelSerializer):
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = DataExport
        fields = ("id", "status", "created_at", "ready_at", "expires_at", "download_url")
        read_only_fields = fields

    def get_download_url(self, obj: DataExport) -> str | None:
        if obj.status != ExportStatus.READY or not obj.file:
            return None
        path = reverse("data-export-download", args=[exports.signed_token(obj)])
        request = self.context.get("request")
        return request.build_absolute_uri(path) if request else path


class DataExportViewSet(
    mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    """PRD-01.7: pedir e consultar exportações dos próprios dados."""

    serializer_class = DataExportSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return DataExport.objects.none()
        return DataExport.objects.filter(user=self.request.user)

    @extend_schema(request=None, responses={202: DataExportSerializer})
    def create(self, request, *args, **kwargs):
        export = exports.request_export(request.user)
        return Response(self.get_serializer(export).data, status=status.HTTP_202_ACCEPTED)


class DataExportDownloadView(APIView):
    """O token assinado é a credencial (válido 24 h); não exige sessão."""

    permission_classes = [permissions.AllowAny]
    authentication_classes: list = []

    @extend_schema(responses={(200, "application/zip"): OpenApiTypes.BINARY})
    def get(self, request, token: str):
        try:
            export = exports.resolve_token(token)
        except DomainError as exc:
            return Response({"detail": exc.message, "code": exc.code}, status=status.HTTP_403_FORBIDDEN)
        return FileResponse(export.file.open("rb"), as_attachment=True, filename=f"agrointel-dados-{export.pk}.zip")
