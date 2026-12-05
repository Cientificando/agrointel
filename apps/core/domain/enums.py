"""Enum com etiqueta, sem dependência do Django.

AG-03 proíbe o domínio de importar Django. Este enum é um `str`, por isso
compara-se diretamente com o valor guardado na base de dados
(`season.status == SeasonStatus.LOST`) e gera `choices` para os modelos.
"""

from enum import Enum


class LabeledEnum(str, Enum):
    label: str

    def __new__(cls, value: str, label: str) -> "LabeledEnum":
        obj = str.__new__(cls, value)
        obj._value_ = value
        obj.label = label
        return obj

    def __str__(self) -> str:
        return str(self.value)

    @classmethod
    def choices(cls) -> list[tuple[str, str]]:
        return [(m.value, m.label) for m in cls]

    @classmethod
    def values(cls) -> list[str]:
        return [m.value for m in cls]


class DataSource(LabeledEnum):
    APP = "app", "App"
    WEB = "web", "Web"
    AGENT = "agent", "Agente de campo"
    USSD = "ussd", "USSD/SMS"
    WHATSAPP = "whatsapp", "WhatsApp"
    SYSTEM = "system", "Sistema"
