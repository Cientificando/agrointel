from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.domain import flags
from apps.core.interfaces.api.permissions import IsOwner, flag_required
from apps.finance.application import loans, services
from apps.finance.domain.enums import PartnerScope
from apps.finance.infrastructure.django.models import LoanApplication

from .authentication import PartnerKeyAuthentication, scope_required
from .serializers import (
    AccessSerializer,
    DecisionSerializer,
    LoanApplicationSerializer,
    PartnerLoanSerializer,
    ScoreSerializer,
)

SCORE_FLAG = flag_required(flags.CREDIT_SCORE)


class PartnerScoreView(APIView):
    """API de parceiros (PRD-19.1–19.4): score de um produtor com consentimento `credit` ativo."""

    authentication_classes = [PartnerKeyAuthentication]
    permission_classes = [SCORE_FLAG, scope_required(PartnerScope.CREDIT_SCORE.value)]

    @extend_schema(responses={200: ScoreSerializer})
    def get(self, request, farmer_id):
        farmer = get_object_or_404(get_user_model(), pk=farmer_id, account_type__in=["farmer", "cooperative"])
        try:
            services.partner_read(
                key=request.auth, farmer=farmer, resource="score", scope=PartnerScope.CREDIT_SCORE.value
            )
        except PermissionError as exc:
            return Response({"detail": str(exc), "code": "consent_required"}, status=status.HTTP_403_FORBIDDEN)
        return Response(ScoreSerializer(services.score_for(farmer)).data)


class MyScoreView(APIView):
    """O produtor vê o próprio score e as razões."""

    permission_classes = [SCORE_FLAG, permissions.IsAuthenticated]

    @extend_schema(responses={200: ScoreSerializer})
    def get(self, request):
        return Response(ScoreSerializer(services.score_for(request.user)).data)


class MyAccessHistoryView(APIView):
    """AG-05 §3: histórico de acessos de parceiros aos dados do produtor."""

    permission_classes = [SCORE_FLAG, permissions.IsAuthenticated]

    @extend_schema(responses={200: AccessSerializer(many=True)})
    def get(self, request):
        return Response(AccessSerializer(services.access_history(request.user), many=True).data)


# ---------- F3.2 · pedidos de crédito (flag `credit`, PRD-19.5) ----------

CREDIT_FLAG = flag_required(flags.CREDIT)


class LoanApplicationViewSet(
    mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    """O produtor pede crédito a uma instituição parceira e acompanha a decisão."""

    serializer_class = LoanApplicationSerializer
    permission_classes = [CREDIT_FLAG, permissions.IsAuthenticated, IsOwner]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return LoanApplication.objects.none()
        return LoanApplication.objects.filter(farmer=self.request.user)

    def perform_create(self, serializer):
        serializer.instance = loans.apply(farmer=self.request.user, **serializer.validated_data)

    @extend_schema(request=None, responses={200: LoanApplicationSerializer})
    @action(detail=True, methods=["post"])
    def withdraw(self, request, pk=None):
        return Response(self.get_serializer(loans.withdraw(self.get_object())).data)


class PartnerLoanViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """A instituição parceira vê os pedidos que recebeu e decide (só com chave de escopo `credit`)."""

    serializer_class = PartnerLoanSerializer
    authentication_classes = [PartnerKeyAuthentication]
    permission_classes = [CREDIT_FLAG, scope_required(PartnerScope.CREDIT.value)]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return LoanApplication.objects.none()
        return loans.for_partner(self.request.auth)

    @extend_schema(request=DecisionSerializer, responses={200: PartnerLoanSerializer})
    @action(detail=True, methods=["post"])
    def decide(self, request, pk=None):
        payload = DecisionSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        try:
            application = loans.decide(key=request.auth, application_id=pk, **payload.validated_data)
        except LoanApplication.DoesNotExist as exc:
            raise NotFound() from exc
        return Response(self.get_serializer(application).data)
