from django.apps import AppConfig


class FinanceConfig(AppConfig):
    name = "apps.finance"
    verbose_name = "Finanças (score e crédito com parceiros)"

    def ready(self) -> None:
        from .interfaces.api import authentication  # noqa: F401 - regista o esquema OpenAPI da chave
