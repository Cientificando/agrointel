from django.apps import AppConfig


class PricesConfig(AppConfig):
    name = "apps.prices"
    verbose_name = "Preços de mercado"

    def ready(self) -> None:
        from apps.core.application.events import subscribe
        from apps.marketplace.domain.events import OfferAccepted

        from .application.services import record_transaction_price

        subscribe(OfferAccepted, record_transaction_price)
