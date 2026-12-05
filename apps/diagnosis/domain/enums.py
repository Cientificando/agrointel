from apps.core.domain.enums import LabeledEnum


class PestKind(LabeledEnum):
    INSECT = "insect", "Insecto / praga"
    FUNGUS = "fungus", "Fungo"
    BACTERIA = "bacteria", "Bactéria"
    VIRUS = "virus", "Vírus"
    DEFICIENCY = "deficiency", "Deficiência nutricional"
    HEALTHY = "healthy", "Planta saudável"


class DiagnosisStatus(LabeledEnum):
    AUTO = "auto", "Automático (confiança alta)"
    PENDING_REVIEW = "pending_review", "A aguardar técnico"
    CONFIRMED = "confirmed", "Confirmado por técnico"
    CORRECTED = "corrected", "Corrigido por técnico"
