from datetime import timedelta

from django.utils import timezone

from apps.prices.domain import rules
from apps.prices.infrastructure.django.models import PricePoint


def record_price(*, recorded_by, **data) -> PricePoint:
    rules.ensure_valid_price(data.get("price_kz"), data.get("source", ""))
    return PricePoint.objects.create(recorded_by=recorded_by, **data)


def summary(*, crop_id, province_id=None, unit: str = "kg", days: int = 30) -> rules.PriceSummary:
    since = timezone.localdate() - timedelta(days=days)
    qs = PricePoint.objects.filter(crop_id=crop_id, unit=unit, observed_on__gte=since)
    if province_id:
        qs = qs.filter(province_id=province_id)
    return rules.summarize(list(qs.values_list("price_kz", flat=True)))
