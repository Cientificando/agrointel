"""Portas de envio de mensagens (CLAUDE.md §6.6)."""

from typing import Protocol, runtime_checkable


class GatewayError(Exception):
    """Falha do fornecedor. A mensagem já vem sanitizada (sem tokens nem corpo da resposta)."""


@runtime_checkable
class NotificationGateway(Protocol):
    def send(self, *, to: str, text: str) -> str:
        """Envia a mensagem e devolve o ID atribuído pelo fornecedor."""
        ...


@runtime_checkable
class SmsGateway(Protocol):
    def send_sms(self, *, to: str, text: str) -> str: ...


@runtime_checkable
class MediaDownloader(Protocol):
    def download(self, media_id: str) -> tuple[bytes, str]:
        """Devolve (conteúdo, tipo MIME) do ficheiro enviado pelo utilizador."""
        ...
