from django.apps import AppConfig


class SubscriptionsConfig(AppConfig):
    name = "apps.subscriptions"
    verbose_name = "Planos e subscrições"

    def ready(self) -> None:
        from apps.core.application.events import subscribe
        from apps.payments.domain.events import PaymentConfirmed

        from .application import services

        subscribe(PaymentConfirmed, services.on_payment_confirmed)
