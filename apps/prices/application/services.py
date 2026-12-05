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


def record_transaction_price(event) -> PricePoint | None:
    """PRD-06.3: preço observado a partir de uma proposta aceite (flag `orders_full`, ADR-011)."""
    from decimal import Decimal

    from apps.core.application.flags import is_enabled
    from apps.core.domain import flags

    if not is_enabled(flags.ORDERS_FULL) or not event.crop_id:
        return None
    per_kg = rules.price_per_kg(Decimal(event.unit_price_kz), event.unit)
    note = f"Encomenda {event.order_id}"
    if per_kg is None or PricePoint.objects.filter(source="transaction", source_note=note).exists():
        return None
    return PricePoint.objects.create(
        crop_id=int(event.crop_id),
        province_id=int(event.province_id),
        market="AgroIntel (encomenda)",
        price_kz=per_kg,
        unit="kg",
        observed_on=timezone.localdate(),
        source="transaction",
        source_note=note,
    )
