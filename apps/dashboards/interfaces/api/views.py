from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.domain.enums import AccountType
from apps.core.domain import flags
from apps.core.interfaces.api.permissions import flag_required
from apps.dashboards.application import services
from apps.dashboards.domain import rules
from apps.subscriptions.interfaces.api.permissions import entitlement_required

FLAG = flag_required(flags.DASHBOARDS)
EXPORT = OpenApiParameter("export", str, enum=["csv"], description="`csv` para descarregar (PRD-12.2)")


class IsInstitutional(permissions.BasePermission):
    """Equipa e instituições financeiras parceiras."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user.is_authenticated and (user.is_staff or user.account_type == AccountType.FINANCIAL))


def _csv(request, rows: list[dict], columns: list[str], name: str):
    if request.query_params.get("export") != "csv":
        return None
    response = HttpResponse(rules.to_csv(rows, columns), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="agrointel-{name}.csv"'
    return response


class CooperativeDashboardView(APIView):
    permission_classes = [FLAG, permissions.IsAuthenticated, entitlement_required("cooperative_dashboard")]

    @extend_schema(parameters=[EXPORT], responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        data = services.cooperative(request.user)
        return _csv(request, data["production"], ["crop", "harvested_kg", "lost_kg"], "cooperativa") or Response(data)


class BuyerDashboardView(APIView):
    permission_classes = [FLAG, permissions.IsAuthenticated, entitlement_required("buyer_dashboard")]

    @extend_schema(parameters=[EXPORT], responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        data = services.buyer(request.user)
        return _csv(request, data["suppliers"], ["supplier", "orders", "total_kz"], "comprador") or Response(data)


class InstitutionalDashboardView(APIView):
    permission_classes = [FLAG, IsInstitutional]

    @extend_schema(parameters=[EXPORT], responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        data = services.institutional()
        columns = ["province", "crop", "producers", "active_seasons", "harvested_kg"]
        return _csv(request, data["rows"], columns, "institucional") or Response(data)
