from django.apps import AppConfig


class MarketplaceConfig(AppConfig):
    name = "apps.marketplace"
    verbose_name = "Marketplace"

    def ready(self) -> None:
        from apps.core.application.events import subscribe
        from apps.marketplace.domain.events import OfferAccepted

        from .application import traceability

        subscribe(OfferAccepted, traceability.on_offer_accepted)
