"""Catálogo inicial de pragas prioritárias (AG-04 §1).

Os tratamentos NÃO são carregados aqui: cada tratamento entra pelo painel
apenas depois de validado por um técnico agrónomo identificado (AG-04 §5).
"""

from .enums import PestKind

PESTS: tuple[tuple[str, str, str, PestKind, tuple[str, ...], str], ...] = (
    (
        "lagarta-do-cartucho",
        "Lagarta-do-cartucho",
        "Spodoptera frugiperda",
        PestKind.INSECT,
        ("milho", "massambala"),
        "Folhas raspadas e furadas, serradura no cartucho, lagartas com Y invertido na cabeça.",
    ),
    (
        "tuta-absoluta",
        "Traça-do-tomateiro",
        "Tuta absoluta",
        PestKind.INSECT,
        ("tomate",),
        "Galerias translúcidas nas folhas, frutos com orifícios e excrementos.",
    ),
    (
        "mosca-da-fruta",
        "Mosca-da-fruta",
        "Bactrocera dorsalis",
        PestKind.INSECT,
        ("tomate", "banana"),
        "Picadas no fruto, polpa amolecida com larvas.",
    ),
    (
        "ferrugem-do-feijao",
        "Ferrugem do feijoeiro",
        "Uromyces appendiculatus",
        PestKind.FUNGUS,
        ("feijao",),
        "Pústulas castanho-avermelhadas na página inferior das folhas.",
    ),
    (
        "mildio-do-tomateiro",
        "Míldio do tomateiro",
        "Phytophthora infestans",
        PestKind.FUNGUS,
        ("tomate", "batata-rena"),
        "Manchas escuras e oleosas nas folhas, bolor esbranquiçado em tempo húmido.",
    ),
    (
        "saudavel",
        "Planta saudável",
        "",
        PestKind.HEALTHY,
        ("milho", "feijao", "tomate"),
        "Sem sintomas visíveis de praga ou doença.",
    ),
)
