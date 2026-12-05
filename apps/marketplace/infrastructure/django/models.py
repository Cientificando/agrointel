from django.conf import settings
from django.db import models

from apps.core.infrastructure.django.models import SyncableModel, TimeStampedModel, TrackedModel
from apps.marketplace.domain.enums import InputRequestStatus, ListingKind, ListingStatus, OfferStatus, OrderStatus, Unit


class Listing(SyncableModel, TrackedModel):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="listings")
    kind = models.CharField("tipo", max_length=16, choices=ListingKind.choices())
    status = models.CharField(
        "estado", max_length=16, choices=ListingStatus.choices(), default=ListingStatus.ACTIVE.value
    )
    title = models.CharField("título", max_length=140)
    description = models.TextField("descrição", blank=True)
    crop = models.ForeignKey("farms.Crop", on_delete=models.SET_NULL, null=True, blank=True)
    quantity = models.DecimalField("quantidade", max_digits=12, decimal_places=2)
    unit = models.CharField("unidade", max_length=8, choices=Unit.choices(), default=Unit.KG.value)
    price_kz = models.DecimalField("preço por unidade (Kz)", max_digits=14, decimal_places=2, null=True, blank=True)
    province = models.ForeignKey("geo.Province", on_delete=models.PROTECT, verbose_name="província")
    available_from = models.DateField("disponível a partir de", null=True, blank=True)
    harvest = models.ForeignKey(
        "seasons.Harvest", on_delete=models.SET_NULL, null=True, blank=True, related_name="listings"
    )
    photo = models.ImageField("fotografia", upload_to="listings/%Y/%m/", null=True, blank=True)

    class Meta(TrackedModel.Meta):
        verbose_name = "anúncio"
        indexes = [
            models.Index(fields=["kind", "status", "province"]),
            models.Index(fields=["updated_at"], name="listing_updated_idx"),
        ]
        constraints = [
            models.CheckConstraint(condition=models.Q(kind__in=ListingKind.values()), name="listing_kind_valid"),
            models.CheckConstraint(condition=models.Q(status__in=ListingStatus.values()), name="listing_status_valid"),
            models.CheckConstraint(condition=models.Q(unit__in=Unit.values()), name="listing_unit_valid"),
            models.CheckConstraint(condition=models.Q(quantity__gte=0), name="listing_qty_non_negative"),
            models.CheckConstraint(
                condition=models.Q(price_kz__isnull=True) | models.Q(price_kz__gte=0), name="listing_price_non_negative"
            ),
        ]

    def __str__(self) -> str:
        return self.title


class Offer(TimeStampedModel):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="offers")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="offers")
    quantity = models.DecimalField("quantidade", max_digits=12, decimal_places=2)
    price_kz = models.DecimalField("preço por unidade (Kz)", max_digits=14, decimal_places=2)
    message = models.TextField("mensagem", blank=True)
    status = models.CharField("estado", max_length=16, choices=OfferStatus.choices(), default=OfferStatus.PENDING.value)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "proposta"
        constraints = [
            models.CheckConstraint(condition=models.Q(status__in=OfferStatus.values()), name="offer_status_valid"),
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="offer_qty_positive"),
            models.CheckConstraint(condition=models.Q(price_kz__gte=0), name="offer_price_non_negative"),
        ]


class Order(TimeStampedModel):
    offer = models.OneToOneField(Offer, on_delete=models.PROTECT, related_name="order")
    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sales")
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="purchases")
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    unit = models.CharField(max_length=8, choices=Unit.choices())
    unit_price_kz = models.DecimalField(max_digits=14, decimal_places=2)
    status = models.CharField(
        "estado", max_length=16, choices=OrderStatus.choices(), default=OrderStatus.CONFIRMED.value
    )

    class Meta(TimeStampedModel.Meta):
        verbose_name = "encomenda"
        constraints = [
            models.CheckConstraint(condition=models.Q(status__in=OrderStatus.values()), name="order_status_valid")
        ]

    @property
    def total_kz(self):
        return self.quantity * self.unit_price_kz


class Review(TimeStampedModel):
    """Avaliação mútua depois da entrega (PRD-07.5)."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="reviews")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews_given")
    target = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews_received")
    rating = models.PositiveSmallIntegerField("avaliação")
    comment = models.CharField("comentário", max_length=500, blank=True)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "avaliação"
        verbose_name_plural = "avaliações"
        constraints = [
            models.UniqueConstraint(fields=["order", "author"], name="one_review_per_party"),
            models.CheckConstraint(
                condition=models.Q(rating__gte=1) & models.Q(rating__lte=5), name="review_rating_1_5"
            ),
        ]


class TraceLot(TimeStampedModel):
    """Lote rastreável de uma encomenda ligada a uma colheita (PRD-10.1)."""

    code = models.CharField("código do lote", max_length=12, unique=True)
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="trace_lot")
    harvest = models.ForeignKey("seasons.Harvest", on_delete=models.PROTECT, related_name="trace_lots")

    class Meta(TimeStampedModel.Meta):
        verbose_name = "lote rastreável"
        verbose_name_plural = "lotes rastreáveis"

    def __str__(self) -> str:
        return self.code


class InputRequest(TimeStampedModel):
    """Pedido de insumo de um membro à sua cooperativa (F3.5, PRD-21.3)."""

    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="input_requests")
    cooperative = models.ForeignKey("accounts.Organization", on_delete=models.CASCADE, related_name="input_requests")
    description = models.CharField("insumo", max_length=140)
    quantity = models.DecimalField("quantidade", max_digits=12, decimal_places=2)
    unit = models.CharField("unidade", max_length=8, choices=Unit.choices(), default=Unit.KG.value)
    status = models.CharField(
        "estado", max_length=16, choices=InputRequestStatus.choices(), default=InputRequestStatus.OPEN.value
    )
    listing = models.ForeignKey(
        Listing, on_delete=models.SET_NULL, null=True, blank=True, related_name="aggregated_requests"
    )

    class Meta(TimeStampedModel.Meta):
        verbose_name = "pedido de insumo"
        verbose_name_plural = "pedidos de insumos"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=InputRequestStatus.values()), name="input_request_status_valid"
            ),
            models.CheckConstraint(condition=models.Q(unit__in=Unit.values()), name="input_request_unit_valid"),
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="input_request_qty_positive"),
        ]

    @property
    def owner_id(self):
        return self.member_id
