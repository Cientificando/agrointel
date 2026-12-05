"""Bot de WhatsApp: interpretação de comandos e textos das respostas (F1.9). Puro, sem Django."""

import unicodedata
from dataclasses import dataclass

from apps.core.domain.enums import LabeledEnum


class BotCommand(LabeledEnum):
    PRICE = "price", "Preço"
    ALERTS = "alerts", "Alertas"
    HELP = "help", "Ajuda"
    IMAGE = "image", "Fotografia"
    UNKNOWN = "unknown", "Desconhecido"


@dataclass(frozen=True)
class ParsedMessage:
    command: BotCommand
    argument: str = ""


HELP_TEXT = (
    "AgroIntel no WhatsApp:\n"
    "• PRECO milho — preços dos últimos 30 dias na sua província\n"
    "• ALERTAS — alertas ativos para as suas explorações\n"
    "• Envie uma fotografia da planta para pedir um diagnóstico\n"
    "• AJUDA — esta mensagem"
)
UNKNOWN_TEXT = "Não percebi a mensagem. Escreva AJUDA para ver o que posso fazer."
NOT_REGISTERED_TEXT = (
    "Este número ainda não está registado na AgroIntel. Crie a sua conta em {site}/registar/ "
    "ou peça ajuda ao agente de campo da sua zona."
)


def _plain(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.strip().lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def parse(message_type: str, text: str = "") -> ParsedMessage:
    if message_type == "image":
        return ParsedMessage(BotCommand.IMAGE)
    words = _plain(text).split()
    if not words:
        return ParsedMessage(BotCommand.UNKNOWN)
    head, rest = words[0], " ".join(words[1:])
    if head in {"preco", "precos"}:
        return ParsedMessage(BotCommand.PRICE, rest)
    if head in {"alertas", "alerta"}:
        return ParsedMessage(BotCommand.ALERTS)
    if head in {"ajuda", "menu", "ola", "help"}:
        return ParsedMessage(BotCommand.HELP)
    return ParsedMessage(BotCommand.UNKNOWN)


def matches_crop(query: str, *names: str) -> bool:
    q = _plain(query)
    return bool(q) and any(_plain(n) == q or _plain(n).startswith(q) for n in names if n)


def valid_signature(body: bytes, header: str, secret: str) -> bool:
    """PRD-17.1: `X-Hub-Signature-256: sha256=<HMAC-SHA256(app_secret, corpo)>`. Sem segredo, recusa."""
    import hashlib
    import hmac

    if not secret or not header.startswith("sha256="):
        return False
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header.removeprefix("sha256="))


def extract_messages(payload: dict) -> list[dict]:
    """Mensagens de um evento da API Cloud do WhatsApp (ignora estados de entrega)."""
    found = []
    for entry in payload.get("entry") or []:
        for change in entry.get("changes") or []:
            for message in (change.get("value") or {}).get("messages") or []:
                if isinstance(message, dict) and message.get("id") and message.get("from"):
                    found.append(message)
    return found
