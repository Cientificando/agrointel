"""Eventos de domínio (AG-01 §4). Dataclasses puras, sem Django."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DomainEvent:
    """Base de todos os eventos. Os campos são IDs em texto, nunca objetos do ORM."""

    @property
    def name(self) -> str:
        return type(self).__name__
