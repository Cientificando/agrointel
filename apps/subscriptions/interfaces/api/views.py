from drf_spectacular.utils import extend_schema
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.domain import flags
from apps.core.interfaces.api.permissions import IsOwner, flag_required
from apps.subscriptions.application import services
from apps.subscriptions.infrastructure.django.models import Plan, Subscription

from .serializers import PlanSerializer, SubscribeSerializer, SubscriptionSerializer

FLAG = flag_required(flags.SUBSCRIPTIONS)


class SubscriptionViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = SubscriptionSerializer
    permission_classes = [FLAG, permissions.IsAuthenticated, IsOwner]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return Subscription.objects.none()
        return Subscription.objects.filter(user=self.request.user).select_related("plan", "payment")

    @extend_schema(request=SubscribeSerializer, responses={201: SubscriptionSerializer})
    def create(self, request):
        payload = SubscribeSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        subscription = services.subscribe(user=request.user, **payload.validated_data)
        return Response(self.get_serializer(subscription).data, status=status.HTTP_201_CREATED)

    @extend_schema(responses={200: PlanSerializer(many=True)})
    @action(detail=False, methods=["get"], permission_classes=[FLAG, permissions.AllowAny])
    def plans(self, request):
        plans = Plan.objects.filter(is_active=True).prefetch_related("entitlements")
        return Response(PlanSerializer(plans, many=True).data)
