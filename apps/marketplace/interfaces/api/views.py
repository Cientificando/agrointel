from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.interfaces.api.permissions import IsOwnerOrReadOnly
from apps.marketplace.application import services
from apps.marketplace.domain.enums import ListingStatus
from apps.marketplace.infrastructure.django.models import Listing, Offer, Order

from .serializers import ListingSerializer, OfferSerializer, OrderSerializer


class ListingViewSet(viewsets.ModelViewSet):
    """PRD-07.2: feed público (leitura) e gestão dos próprios anúncios."""

    serializer_class = ListingSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
    filterset_fields = ("kind", "status", "province", "crop")
    search_fields = ("title", "description")
    ordering_fields = ("created_at", "price_kz")

    def get_queryset(self):
        qs = Listing.objects.select_related("owner", "province", "crop")
        if self.action == "list" and "status" not in self.request.query_params:
            qs = qs.filter(status=ListingStatus.ACTIVE.value)
        return qs

    def perform_create(self, serializer):
        serializer.instance = services.publish_listing(owner=self.request.user, **serializer.validated_data)

    def perform_destroy(self, instance):
        instance.soft_delete()  # PRD-15.4: a eliminação propaga-se na sincronização

    def perform_update(self, serializer):
        serializer.instance = services.update_listing(serializer.instance, **serializer.validated_data)

    @action(detail=False, methods=["get"], permission_classes=[permissions.IsAuthenticated])
    def mine(self, request):
        page = self.paginate_queryset(Listing.objects.filter(owner=request.user))
        return self.get_paginated_response(self.get_serializer(page, many=True).data)


class OfferViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = OfferSerializer
    filterset_fields = ("listing", "status")

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return Offer.objects.none()
        user = self.request.user
        return Offer.objects.filter(Q(author=user) | Q(listing__owner=user)).select_related("listing")

    def perform_create(self, serializer):
        data = dict(serializer.validated_data)
        listing = data.pop("listing")
        serializer.instance = services.make_offer(author=self.request.user, listing=listing, **data)

    @extend_schema(request=None, responses={201: OrderSerializer})
    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        order = services.accept_offer(self.get_object(), by_user=request.user)
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=None, responses={200: OfferSerializer})
    @action(detail=True, methods=["post"])
    def decline(self, request, pk=None):
        offer = services.decline_offer(self.get_object(), by_user=request.user)
        return Response(self.get_serializer(offer).data)


class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = OrderSerializer
    filterset_fields = ("status",)

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # geração do esquema OpenAPI
            return Order.objects.none()
        user = self.request.user
        return Order.objects.filter(Q(seller=user) | Q(buyer=user))
