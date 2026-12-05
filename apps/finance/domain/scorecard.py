"""Scorecard agrícola explicável e determinístico (ADR-016, PRD-19.2, PRD-19.3).

Só usa dados de produção e comércio. Nenhum atributo pessoal (nome, idade, sexo, telefone, província de
residência, língua...) faz parte de `ScoreInputs`.
"""

from dataclasses import dataclass

SCORE_VERSION = "agro-v1"
MAX_SCORE = 1000


@dataclass(frozen=True)
class ScoreInputs:
    completed_seasons: int
    activities_per_season: float
    productivity_ratio: float | None  # produtividade / mediana provincial da mesma cultura
    delivered_orders: int
    average_rating: float | None
    reviews: int


@dataclass(frozen=True)
class Reason:
    factor: str
    points: int
    text: str


@dataclass(frozen=True)
class ScoreResult:
    score: int
    score_version: str
    reasons: tuple[Reason, ...]
    contributions: tuple[Reason, ...]


def _contributions(i: ScoreInputs) -> list[Reason]:
    seasons = round(min(i.completed_seasons, 5) / 5 * 250)
    regularity = round(min(i.activities_per_season, 6.0) / 6 * 150)
    ratio = min(max(i.productivity_ratio or 0.0, 0.0), 1.5)
    productivity = round(ratio / 1.5 * 250)
    orders = round(min(i.delivered_orders, 10) / 10 * 200)
    rating = round((i.average_rating - 1) / 4 * 150) if i.reviews and i.average_rating else 0
    prod_text = (
        f"Produtividade de {round(ratio * 100)}% da mediana da província para a mesma cultura"
        if i.productivity_ratio is not None
        else "Sem colheitas suficientes para comparar a produtividade"
    )
    rating_text = (
        f"Avaliação média de {i.average_rating:.1f} em {i.reviews} encomendas".replace(".", ",")
        if i.reviews and i.average_rating
        else "Ainda sem avaliações de compradores"
    )
    return [
        Reason("completed_seasons", seasons, f"{i.completed_seasons} campanhas concluídas"),
        Reason(
            "record_regularity",
            regularity,
            f"{i.activities_per_season:.1f} atividades registadas por campanha".replace(".", ","),
        ),
        Reason("productivity", productivity, prod_text),
        Reason("delivered_orders", orders, f"{i.delivered_orders} encomendas entregues"),
        Reason("ratings", rating, rating_text),
    ]


def compute(inputs: ScoreInputs) -> ScoreResult:
    contributions = _contributions(inputs)
    score = min(sum(c.points for c in contributions), MAX_SCORE)
    reasons: list[Reason] = []
    covered = 0
    for c in sorted(contributions, key=lambda r: (-r.points, r.factor)):
        if c.points <= 0 or covered >= 0.8 * score:
            break
        reasons.append(c)
        covered += c.points
    return ScoreResult(
        score=score, score_version=SCORE_VERSION, reasons=tuple(reasons), contributions=tuple(contributions)
    )


def median(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    return ordered[mid] if len(ordered) % 2 else (ordered[mid - 1] + ordered[mid]) / 2
