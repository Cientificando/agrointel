from drf_spectacular.utils import extend_schema
from rest_framework import generics, mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.accounts.application import services
from apps.accounts.domain import rules
from apps.accounts.infrastructure.django.models import Consent

from .serializers import (
    ConsentSerializer,
    OtpRequestResultSerializer,
    OtpVerifySerializer,
    RegisterSerializer,
    UserSerializer,
)


class ThrottledTokenObtainPairView(TokenObtainPairView):
    """Login com limite de pedidos (CLAUDE.md §12)."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    @extend_schema(request=RegisterSerializer, responses={201: UserSerializer})
    def post(self, request):
        payload = RegisterSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        data = dict(payload.validated_data)
        province = data.pop("province", None)
        user = services.register_user(province_id=province, **data)
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class ConsentViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = ConsentSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return Consent.objects.none()
        return Consent.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"])
    def revoke(self, request, pk=None):
        consent = services.revoke_consent(self.get_object())
        return Response(self.get_serializer(consent).data)


class OtpRequestView(APIView):
    """PRD-01.4: envia um código de 6 dígitos por SMS para o telefone da conta."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp"

    @extend_schema(request=None, responses={202: OtpRequestResultSerializer})
    def post(self, request):
        services.request_otp(request.user)
        body = {"detail": "Enviámos um código por SMS.", "expires_in": rules.OTP_TTL_SECONDS}
        return Response(body, status=status.HTTP_202_ACCEPTED)


class OtpVerifyView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp"

    @extend_schema(request=OtpVerifySerializer, responses={200: UserSerializer})
    def post(self, request):
        payload = OtpVerifySerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        user = services.verify_otp(request.user, payload.validated_data["code"])
        return Response(UserSerializer(user).data)
