"""Catálogo inicial de culturas (PRD-02.2). Ciclos típicos indicativos."""

from .enums import CropCategory

CROPS: tuple[tuple[str, str, str, CropCategory, int | None], ...] = (
    ("milho", "Milho", "Zea mays", CropCategory.CEREAL, 120),
    ("arroz", "Arroz", "Oryza sativa", CropCategory.CEREAL, 130),
    ("massambala", "Massambala (sorgo)", "Sorghum bicolor", CropCategory.CEREAL, 110),
    ("massango", "Massango (milheto)", "Pennisetum glaucum", CropCategory.CEREAL, 100),
    ("feijao", "Feijão", "Phaseolus vulgaris", CropCategory.LEGUME, 90),
    ("amendoim", "Amendoim", "Arachis hypogaea", CropCategory.LEGUME, 120),
    ("soja", "Soja", "Glycine max", CropCategory.LEGUME, 110),
    ("mandioca", "Mandioca", "Manihot esculenta", CropCategory.TUBER, 365),
    ("batata-doce", "Batata-doce", "Ipomoea batatas", CropCategory.TUBER, 120),
    ("batata-rena", "Batata-rena", "Solanum tuberosum", CropCategory.TUBER, 100),
    ("tomate", "Tomate", "Solanum lycopersicum", CropCategory.VEGETABLE, 110),
    ("cebola", "Cebola", "Allium cepa", CropCategory.VEGETABLE, 120),
    ("couve", "Couve", "Brassica oleracea", CropCategory.VEGETABLE, 80),
    ("banana", "Banana", "Musa spp.", CropCategory.FRUIT, None),
    ("cafe", "Café", "Coffea canephora", CropCategory.CASH, None),
)
