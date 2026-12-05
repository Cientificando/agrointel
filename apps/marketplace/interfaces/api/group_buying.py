from drf_spectacular.utils import extend_schema
from rest_framework import mixins, permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.models import Organization
from apps.core.domain import flags
from apps.core.interfaces.api.permissions import IsOwner, flag_required
from apps.geo.models import Province
from apps.marketplace.application import group_buying
from apps.marketplace.domain.enums import Unit
from apps.marketplace.infrastructure.django.models import InputRequest

from .serializers import ListingSerializer


class InputRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = InputRequest
        fields = ("id", "cooperative", "description", "quantity", "unit", "status", "listing", "created_at")
        read_only_fields = ("id", "status", "listing", "created_at")


class AggregateSerializer(serializers.Serializer):
    cooperative = serializers.PrimaryKeyRelatedField(queryset=Organization.objects.all())
    description = serializers.CharField(max_length=140)
    unit = serializers.ChoiceField(choices=Unit.choices())
    province = serializers.PrimaryKeyRelatedField(queryset=Province.objects.all())


class InputRequestViewSet(
    mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    """F3.5 (flag `group_buying`): pedidos de insumos do membro e agregação pela cooperativa."""

    serializer_class = InputRequestSerializer
    permission_classes = [flag_required(flags.GROUP_BUYING), permissions.IsAuthenticated, IsOwner]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return InputRequest.objects.none()
        return InputRequest.objects.filter(member=self.request.user)

    def perform_create(self, serializer):
        serializer.instance = group_buying.request_input(member=self.request.user, **serializer.validated_data)

    @extend_schema(request=AggregateSerializer, responses={201: ListingSerializer})
    @action(detail=False, methods=["post"])
    def aggregate(self, request):
        payload = AggregateSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        listing = group_buying.aggregate(admin=request.user, **payload.validated_data)
        return Response(ListingSerializer(listing).data, status=status.HTTP_201_CREATED)
