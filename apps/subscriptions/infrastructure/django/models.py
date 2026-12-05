from django.conf import settings
from django.db import models

from apps.core.infrastructure.django.models import TimeStampedModel
from apps.subscriptions.domain.enums import Feature, SubscriptionStatus


class Plan(TimeStampedModel):
    code = models.SlugField("código", max_length=32, unique=True)
    name = models.CharField("nome", max_length=80)
    price_kz = models.DecimalField("preço por período (Kz)", max_digits=14, decimal_places=2, default=0)
    period_days = models.PositiveIntegerField("período (dias)", default=30)
    notes = models.CharField("notas", max_length=255, blank=True)
    is_active = models.BooleanField("disponível", default=True)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "plano"
        ordering = ("code",)
        constraints = [
            models.CheckConstraint(condition=models.Q(price_kz__gte=0), name="plan_price_non_negative"),
            models.CheckConstraint(condition=models.Q(period_days__gt=0), name="plan_period_positive"),
        ]

    def __str__(self) -> str:
        return self.name


class Entitlement(TimeStampedModel):
    plan = models.ForeignKey(Plan, on_delete=models.CASCADE, related_name="entitlements")
    feature = models.CharField("funcionalidade", max_length=48, choices=Feature.choices())

    class Meta(TimeStampedModel.Meta):
        verbose_name = "funcionalidade do plano"
        verbose_name_plural = "funcionalidades do plano"
        constraints = [
            models.UniqueConstraint(fields=["plan", "feature"], name="unique_plan_feature"),
            models.CheckConstraint(condition=models.Q(feature__in=Feature.values()), name="entitlement_feature_valid"),
        ]


class Subscription(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="subscriptions")
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions")
    status = models.CharField(
        "estado", max_length=16, choices=SubscriptionStatus.choices(), default=SubscriptionStatus.PENDING.value
    )
    starts_at = models.DateTimeField("início", null=True, blank=True)
    ends_at = models.DateTimeField("fim", null=True, blank=True)
    payment = models.OneToOneField(
        "payments.PaymentIntent", on_delete=models.SET_NULL, null=True, blank=True, related_name="subscription"
    )

    class Meta(TimeStampedModel.Meta):
        verbose_name = "subscrição"
        verbose_name_plural = "subscrições"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=SubscriptionStatus.values()), name="subscription_status_valid"
            ),
        ]

    @property
    def owner_id(self):
        return self.user_id
