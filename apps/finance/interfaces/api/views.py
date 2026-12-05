from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.domain import flags
from apps.core.interfaces.api.permissions import flag_required
from apps.finance.application import services
from apps.finance.domain.enums import PartnerScope

from .authentication import PartnerKeyAuthentication, scope_required
from .serializers import AccessSerializer, ScoreSerializer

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
