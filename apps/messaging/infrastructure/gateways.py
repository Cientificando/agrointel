"""Adaptadores das portas de mensagens (Fake, Console, WhatsApp Cloud, SMS HTTP)."""

import logging
import uuid
from typing import ClassVar

from django.conf import settings
from django.utils.module_loading import import_string

from apps.core.infrastructure.http import Transport, request_json
from apps.messaging.domain.ports import GatewayError, MediaDownloader, NotificationGateway, SmsGateway

logger = logging.getLogger(__name__)


class FakeNotificationGateway:
    """Determinístico, para testes. `fail_next` simula falhas consecutivas do fornecedor."""

    outbox: ClassVar[list[dict]] = []
    fail_next: ClassVar[int] = 0

    def send(self, *, to: str, text: str) -> str:
        if FakeNotificationGateway.fail_next > 0:
            FakeNotificationGateway.fail_next -= 1
            raise GatewayError("Fornecedor simulado indisponível.")
        message_id = f"fake-{len(self.outbox) + 1}"
        self.outbox.append({"to": to, "text": text, "id": message_id})
        return message_id

    @classmethod
    def reset(cls) -> None:
        cls.outbox.clear()
        cls.fail_next = 0


class ConsoleNotificationGateway:
    """Desenvolvimento: escreve a mensagem no log em vez de a enviar."""

    def send(self, *, to: str, text: str) -> str:
        logger.info("[mensagem para %s] %s", to, text)
        return f"console-{uuid.uuid4().hex[:12]}"


class WhatsAppCloudGateway:
    """API Graph da Meta (WhatsApp Cloud API): mensagem de texto.

    Só é usado quando `WHATSAPP_TOKEN` e `WHATSAPP_PHONE_ID` estão definidos.
    """

    def __init__(self, *, token: str, phone_id: str, api_version: str = "v21.0", transport: Transport = request_json):
        self.token, self.phone_id, self.api_version, self.transport = token, phone_id, api_version, transport

    def send(self, *, to: str, text: str) -> str:
        url = f"https://graph.facebook.com/{self.api_version}/{self.phone_id}/messages"
        payload = {
            "messaging_product": "whatsapp",
            "to": to.lstrip("+"),
            "type": "text",
            "text": {"preview_url": False, "body": text},
        }
        status, body = self.transport("POST", url, payload=payload, headers={"Authorization": f"Bearer {self.token}"})
        if status != 200 or not isinstance(body, dict):
            raise GatewayError(f"WhatsApp respondeu HTTP {status}.")
        try:
            return str(body["messages"][0]["id"])
        except (KeyError, IndexError, TypeError) as exc:
            raise GatewayError("Resposta do WhatsApp sem ID de mensagem.") from exc


class FakeSmsGateway:
    """Determinístico, para testes e desenvolvimento (escreve no log; útil para ver o OTP)."""

    outbox: ClassVar[list[dict]] = []

    def send_sms(self, *, to: str, text: str) -> str:
        message_id = f"fake-sms-{len(self.outbox) + 1}"
        self.outbox.append({"to": to, "text": text, "id": message_id})
        logger.info("[SMS para %s] %s", to, text)
        return message_id

    @classmethod
    def reset(cls) -> None:
        cls.outbox.clear()


class HttpSmsGateway:
    """Adaptador genérico para um agregador SMS com API HTTP + JSON.

    Envia `POST SMS_HTTP_URL` com `{"to", "from", "text"}` e o cabeçalho
    `Authorization: Bearer SMS_HTTP_TOKEN`; aceita `id` ou `message_id` na resposta.
    O contrato exato do operador escolhido é confirmado na integração.
    """

    def __init__(self, *, url: str, token: str, sender: str = "AgroIntel", transport: Transport = request_json):
        self.url, self.token, self.sender, self.transport = url, token, sender, transport

    def send_sms(self, *, to: str, text: str) -> str:
        payload = {"to": to, "from": self.sender, "text": text}
        status, body = self.transport(
            "POST", self.url, payload=payload, headers={"Authorization": f"Bearer {self.token}"}
        )
        if status not in (200, 201, 202):
            raise GatewayError(f"Agregador SMS respondeu HTTP {status}.")
        if isinstance(body, dict):
            return str(body.get("id") or body.get("message_id") or "")
        return ""


def get_whatsapp_gateway() -> NotificationGateway:
    if settings.WHATSAPP_TOKEN and settings.WHATSAPP_PHONE_ID:
        return WhatsAppCloudGateway(
            token=settings.WHATSAPP_TOKEN,
            phone_id=settings.WHATSAPP_PHONE_ID,
            api_version=settings.WHATSAPP_API_VERSION,
        )
    gateway = import_string(settings.NOTIFICATION_GATEWAY)()
    if not isinstance(gateway, NotificationGateway):
        raise TypeError(f"{settings.NOTIFICATION_GATEWAY} não implementa NotificationGateway.")
    return gateway


def get_sms_gateway() -> SmsGateway:
    if settings.SMS_HTTP_URL and settings.SMS_HTTP_TOKEN:
        return HttpSmsGateway(url=settings.SMS_HTTP_URL, token=settings.SMS_HTTP_TOKEN, sender=settings.SMS_SENDER)
    return FakeSmsGateway()


class FakeMediaDownloader:
    """Testes: devolve o ficheiro registado em `files[media_id]`."""

    files: ClassVar[dict[str, tuple[bytes, str]]] = {}

    def download(self, media_id: str) -> tuple[bytes, str]:
        if media_id not in self.files:
            raise GatewayError("Ficheiro de media inexistente.")
        return self.files[media_id]


class GraphMediaDownloader:
    """Media do WhatsApp Cloud: obtém o URL do ficheiro e descarrega-o com o token."""

    def __init__(
        self, *, token: str, api_version: str = "v21.0", transport: Transport = request_json, fetch=None
    ) -> None:
        from apps.core.infrastructure.http import request_bytes

        self.token, self.api_version, self.transport = token, api_version, transport
        self.fetch = fetch or request_bytes

    def download(self, media_id: str) -> tuple[bytes, str]:
        auth = {"Authorization": f"Bearer {self.token}"}
        status, meta = self.transport("GET", f"https://graph.facebook.com/{self.api_version}/{media_id}", headers=auth)
        if status != 200 or not isinstance(meta, dict) or "url" not in meta:
            raise GatewayError(f"WhatsApp respondeu HTTP {status} ao pedir a media.")
        code, content = self.fetch(meta["url"], headers=auth)
        if code != 200:
            raise GatewayError(f"WhatsApp respondeu HTTP {code} ao descarregar a media.")
        return content, str(meta.get("mime_type", "application/octet-stream"))


def get_media_downloader() -> MediaDownloader:
    if settings.WHATSAPP_TOKEN:
        return GraphMediaDownloader(token=settings.WHATSAPP_TOKEN, api_version=settings.WHATSAPP_API_VERSION)
    return FakeMediaDownloader()
