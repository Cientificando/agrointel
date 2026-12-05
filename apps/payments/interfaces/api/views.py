from drf_spectacular.utils import extend_schema
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.response import Response

from apps.core.domain import flags
from apps.core.interfaces.api.permissions import IsOwner, flag_required
from apps.payments.application import services
from apps.payments.infrastructure.django.models import PaymentIntent

from .serializers import PaymentIntentSerializer, PayOrderSerializer


class PaymentViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """PRD-07.6 / PRD-09.1 (flag `payments`)."""

    serializer_class = PaymentIntentSerializer
    permission_classes = [flag_required(flags.PAYMENTS), permissions.IsAuthenticated, IsOwner]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return PaymentIntent.objects.none()
        return PaymentIntent.objects.filter(payer=self.request.user)

    @extend_schema(request=PayOrderSerializer, responses={201: PaymentIntentSerializer})
    def create(self, request):
        payload = PayOrderSerializer(data=request.data, context={"request": request})
        payload.is_valid(raise_exception=True)
        intent = services.pay_order(payer=request.user, **payload.validated_data)
        return Response(self.get_serializer(intent).data, status=status.HTTP_201_CREATED)
