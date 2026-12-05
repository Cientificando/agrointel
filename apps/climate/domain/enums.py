from apps.core.domain.enums import LabeledEnum


class AlertSeverity(LabeledEnum):
    INFO = "info", "Informação"
    WARNING = "warning", "Atenção"
    CRITICAL = "critical", "Crítico"


class RuleKind(LabeledEnum):
    RAIN_24H = "rain_24h", "Chuva prevista nas próximas horas"
    HEAT_STREAK = "heat_streak", "Temperatura máxima elevada durante vários dias"
    FUNGAL_RISK = "fungal_risk", "Humidade e temperatura favoráveis a fungos"
    PEST_PRESSURE = "pest_pressure", "Diagnósticos da mesma praga no município"
