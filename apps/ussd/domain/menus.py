"""Máquina de estados USSD (F3.6, ADR-017). Pura: o estado é o próprio `text` acumulado."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

MAX_LENGTH = 182
ROOT = "AgroIntel\n1 Preços\n2 Alertas\n3 Registar colheita\n0 Sair"
NOT_REGISTERED = "Número não registado na AgroIntel. Registe-se na app, na web ou com o agente de campo."
BYE = "Obrigado. Até breve."
INVALID = "Opção inválida. Volte a marcar o código."


@dataclass(frozen=True)
class Reply:
    text: str
    end: bool

    def render(self) -> str:
        """Resposta `CON`/`END` com no máximo 182 caracteres (PRD-22.1)."""
        prefix = "END " if self.end else "CON "
        body = (
            self.text if len(prefix) + len(self.text) <= MAX_LENGTH else self.text[: MAX_LENGTH - len(prefix) - 1] + "…"
        )
        return prefix + body


def con(text: str) -> Reply:
    return Reply(text, end=False)


def end(text: str) -> Reply:
    return Reply(text, end=True)


def steps(text: str) -> list[str]:
    return [part.strip() for part in (text or "").split("*")] if text else []


def numbered(title: str, options: list[str]) -> str:
    lines = [title]
    for i, option in enumerate(options, start=1):
        candidate = "\n".join([*lines, f"{i} {option}"])
        if len(candidate) > MAX_LENGTH - 4:
            break
        lines.append(f"{i} {option}")
    return "\n".join(lines)


def pick(choice: str, count: int) -> int | None:
    """Índice (0-based) da opção escolhida, ou None se inválida."""
    return int(choice) - 1 if choice.isdigit() and 1 <= int(choice) <= count else None


def quantity(value: str) -> Decimal | None:
    try:
        amount = Decimal(value.replace(",", "."))
    except (InvalidOperation, ValueError):
        return None
    return amount if 0 < amount <= Decimal("1000000") else None
