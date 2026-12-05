"""Regras puras do assistente: divisão em excertos, BM25, citações e limites (PRD-13)."""

import math
import re
import unicodedata
from collections import Counter

from apps.core.domain.errors import RateLimited

MAX_QUESTIONS_PER_HOUR = 30
CHUNK_CHARS = 900
TOP_K = 4

NO_SOURCE_ANSWER = (
    "Não tenho fonte validada para responder a essa pergunta. "
    "Sugiro que fale com um técnico agrónomo ou com o agente de campo da sua zona."
)
OFF_TOPIC_ANSWER = "Só posso responder a perguntas sobre agricultura e a gestão da sua exploração."

# Palavras gramaticais do português, ignoradas na pesquisa (não é conteúdo agronómico).
STOPWORDS = frozenset(
    "a o as os um uma uns umas de do da dos das em no na nos nas por pelo pela para com sem e ou que "
    "se ao aos à às é são ser foi como mais menos muito pouco qual quais quando onde porque já não sim "
    "eu tu ele ela nós vós eles elas meu minha seu sua isto isso aquilo este esta esse essa há tem ter "
    "sobre diz dizer fazer faco posso pode devo deve preciso quero saber".split()
)


def ensure_under_rate_limit(questions_last_hour: int) -> None:
    if questions_last_hour >= MAX_QUESTIONS_PER_HOUR:
        raise RateLimited(
            "Chegou ao limite de 30 perguntas por hora. Tente de novo mais tarde.", "assistant_rate_limited"
        )


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


_STOPWORDS_NORMALIZED = frozenset(normalize(w) for w in STOPWORDS)


def tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", normalize(text)) if len(t) > 1 and t not in _STOPWORDS_NORMALIZED]


def chunk_text(text: str, max_chars: int = CHUNK_CHARS) -> list[str]:
    """Agrupa parágrafos em excertos até `max_chars`; parágrafos longos são cortados por frases."""
    paragraphs = [" ".join(p.split()) for p in re.split(r"\n\s*\n", text) if p.strip()]
    pieces: list[str] = []
    for paragraph in paragraphs:
        if len(paragraph) <= max_chars:
            pieces.append(paragraph)
            continue
        sentence_buf = ""
        for sentence in re.split(r"(?<=[.!?])\s+", paragraph):
            if sentence_buf and len(sentence_buf) + len(sentence) + 1 > max_chars:
                pieces.append(sentence_buf)
                sentence_buf = ""
            sentence_buf = f"{sentence_buf} {sentence}".strip()
        if sentence_buf:
            pieces.append(sentence_buf)
    chunks: list[str] = []
    current = ""
    for piece in pieces:
        if current and len(current) + len(piece) + 2 > max_chars:
            chunks.append(current)
            current = ""
        current = f"{current}\n\n{piece}".strip()
    if current:
        chunks.append(current)
    return chunks


def bm25_scores(query: str, documents: list[str], k1: float = 1.5, b: float = 0.75) -> list[float]:
    """Okapi BM25 simples. Devolve uma pontuação por documento (0 = sem termos em comum)."""
    terms = set(tokenize(query))
    docs = [tokenize(d) for d in documents]
    if not terms or not docs:
        return [0.0] * len(documents)
    n = len(docs)
    avgdl = sum(len(d) for d in docs) / n or 1.0
    df = Counter(t for d in docs for t in set(d) if t in terms)
    scores = []
    for d in docs:
        tf = Counter(d)
        score = 0.0
        for t in terms:
            if tf[t] == 0:
                continue
            idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
            score += idf * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b + b * len(d) / avgdl))
        scores.append(score)
    return scores


def parse_citations(text: str, available: int) -> tuple[int, ...]:
    """Índices [n] citados na resposta, válidos e sem repetição, pela ordem em que aparecem."""
    seen: list[int] = []
    for match in re.findall(r"\[(\d{1,2})\]", text):
        index = int(match)
        if 1 <= index <= available and index not in seen:
            seen.append(index)
    return tuple(seen)
