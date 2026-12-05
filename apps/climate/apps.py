from django.apps import AppConfig


class ClimateConfig(AppConfig):
    name = "apps.climate"
    verbose_name = "Clima e alertas"

    def ready(self) -> None:
        from .application import subscribers

        subscribers.register()
