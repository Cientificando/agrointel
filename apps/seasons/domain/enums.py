from apps.core.domain.enums import LabeledEnum


class SeasonStatus(LabeledEnum):
    PLANNED = "planned", "Planeada"
    ACTIVE = "active", "Em curso"
    HARVESTED = "harvested", "Colhida"
    LOST = "lost", "Perdida"


class ActivityKind(LabeledEnum):
    LAND_PREP = "land_prep", "Preparação do solo"
    PLANTING = "planting", "Sementeira"
    FERTILIZING = "fertilizing", "Adubação"
    SPRAYING = "spraying", "Pulverização"
    WEEDING = "weeding", "Sacha / monda"
    IRRIGATION = "irrigation", "Rega"
    HARVEST = "harvest", "Colheita"
    TRANSPORT = "transport", "Transporte"
    OTHER = "other", "Outra"


class HarvestQuality(LabeledEnum):
    A = "A", "Primeira"
    B = "B", "Segunda"
    C = "C", "Terceira / refugo"


CLOSED_STATUSES = frozenset({SeasonStatus.HARVESTED, SeasonStatus.LOST})
