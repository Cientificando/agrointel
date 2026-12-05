from django.apps import AppConfig


class MessagingConfig(AppConfig):
    name = "apps.messaging"
    verbose_name = "Mensagens e notificações"

    def ready(self) -> None:
        from .application import subscribers

        subscribers.register()
