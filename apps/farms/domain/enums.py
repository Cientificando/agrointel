from apps.core.domain.enums import LabeledEnum


class CropCategory(LabeledEnum):
    CEREAL = "cereal", "Cereal"
    LEGUME = "legume", "Leguminosa"
    TUBER = "tuber", "Raiz / tubérculo"
    VEGETABLE = "vegetable", "Hortícola"
    FRUIT = "fruit", "Fruteira"
    CASH = "cash", "Cultura de rendimento"


class Irrigation(LabeledEnum):
    RAINFED = "rainfed", "Sequeiro"
    IRRIGATED = "irrigated", "Regadio"
