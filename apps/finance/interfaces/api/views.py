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
from apps.finance.application import insurance, loans, services
from apps.finance.domain.enums import PartnerScope
from apps.finance.infrastructure.django.models import (
    InsuranceClaim,
    InsurancePolicy,
    InsuranceProduct,
    LoanApplication,
)

from .authentication import PartnerKeyAuthentication, scope_required
from .serializers import (
    AccessSerializer,
    ClaimDecisionSerializer,
    DecisionSerializer,
    InsuranceClaimSerializer,
    InsurancePolicySerializer,
    InsuranceProductSerializer,
    LoanApplicationSerializer,
    PartnerLoanSerializer,
    QuoteRequestSerializer,
    QuoteSerializer,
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


# ---------- F3.3 · seguro paramétrico (flag `insurance`, PRD-20.1) ----------

INSURANCE_FLAG = flag_required(flags.INSURANCE)


class InsuranceProductViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Produtos disponíveis e cotação, para o produtor."""

    serializer_class = InsuranceProductSerializer
    permission_classes = [INSURANCE_FLAG, permissions.IsAuthenticated]

    def get_queryset(self):
        return InsuranceProduct.objects.filter(is_active=True)

    @extend_schema(request=QuoteRequestSerializer, responses={200: QuoteSerializer})
    @action(detail=False, methods=["post"])
    def quote(self, request):
        payload = QuoteRequestSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        product = get_object_or_404(InsuranceProduct, pk=payload.validated_data["product"], is_active=True)
        return Response(QuoteSerializer(insurance.quote(product, payload.validated_data["insured_amount_kz"])).data)


class InsurancePolicyViewSet(
    mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    serializer_class = InsurancePolicySerializer
    permission_classes = [INSURANCE_FLAG, permissions.IsAuthenticated, IsOwner]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return InsurancePolicy.objects.none()
        return InsurancePolicy.objects.filter(farmer=self.request.user).select_related("claim")

    def perform_create(self, serializer):
        serializer.instance = insurance.buy_policy(farmer=self.request.user, **serializer.validated_data)


class PartnerInsuranceProductViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    """O parceiro segurador define os seus produtos (chave com escopo `insurance`)."""

    serializer_class = InsuranceProductSerializer
    authentication_classes = [PartnerKeyAuthentication]
    permission_classes = [INSURANCE_FLAG, scope_required(PartnerScope.INSURANCE.value)]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return InsuranceProduct.objects.none()
        return InsuranceProduct.objects.filter(partner_id=self.request.auth.organization_id)

    def perform_create(self, serializer):
        serializer.instance = insurance.create_product(key=self.request.auth, **serializer.validated_data)


class PartnerClaimViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = InsuranceClaimSerializer
    authentication_classes = [PartnerKeyAuthentication]
    permission_classes = [INSURANCE_FLAG, scope_required(PartnerScope.INSURANCE.value)]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return InsuranceClaim.objects.none()
        return insurance.claims_for(self.request.auth)

    @extend_schema(request=ClaimDecisionSerializer, responses={200: InsuranceClaimSerializer})
    @action(detail=True, methods=["post"])
    def decide(self, request, pk=None):
        payload = ClaimDecisionSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        try:
            claim = insurance.decide_claim(key=request.auth, claim_id=pk, **payload.validated_data)
        except InsuranceClaim.DoesNotExist as exc:
            raise NotFound() from exc
        return Response(self.get_serializer(claim).data)
