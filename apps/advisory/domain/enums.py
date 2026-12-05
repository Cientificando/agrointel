from apps.core.domain.enums import LabeledEnum


class DocumentStatus(LabeledEnum):
    DRAFT = "draft", "Rascunho (por validar)"
    VALIDATED = "validated", "Validado por técnico"
    RETIRED = "retired", "Retirado"


class MessageRole(LabeledEnum):
    USER = "user", "Produtor"
    ASSISTANT = "assistant", "Assistente"
