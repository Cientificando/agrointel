"""Adaptadores da porta LLMProvider (AG-04 §2, ADR-013)."""

import logging
from typing import Any

from django.conf import settings

from apps.advisory.domain import rules
from apps.advisory.domain.ports import FarmerContext, LLMAnswer, LLMProvider, Passage

logger = logging.getLogger(__name__)

OFF_TOPIC_MARKER = "FORA_DO_AMBITO"

SYSTEM_PROMPT = """És o assistente agronómico da AgroIntel, para produtores em Angola.

Regras:
- Responde só com base nos excertos numerados que te são dados. Não uses outro conhecimento.
- Cita cada afirmação com o número do excerto entre parênteses retos, por exemplo [1] ou [2].
- Escreve em português claro e simples, em frases curtas, como se falasses com um produtor no campo.
- Não indiques doses, produtos ou misturas que não estejam escritos nos excertos.
- Se os excertos não chegam para responder, diz que não tens fonte validada e sugere falar com um técnico agrónomo.
- Se a pergunta não é sobre agricultura ou a gestão da exploração, responde apenas: FORA_DO_AMBITO"""


def build_user_message(*, question: str, passages: list[Passage], context: FarmerContext) -> str:
    excerpts = "\n\n".join(f"[{i}] {p.title} — {p.source}\n{p.text}" for i, p in enumerate(passages, start=1))
    profile = []
    if context.province:
        profile.append(f"Província: {context.province}")
    if context.crops:
        profile.append(f"Culturas em curso: {', '.join(context.crops)}")
    profile_text = "\n".join(profile) or "Sem dados de exploração."
    return f"Excertos validados:\n\n{excerpts}\n\nContexto do produtor:\n{profile_text}\n\nPergunta: {question}"


class FakeLLM:
    """Extrativo e determinístico: devolve o excerto mais relevante com a fonte."""

    def answer(self, *, question: str, passages: list[Passage], context: FarmerContext) -> LLMAnswer:
        if not passages:
            return LLMAnswer(text=rules.NO_SOURCE_ANSWER, refused=True)
        best = passages[0]
        excerpt = best.text if len(best.text) <= 600 else best.text[:600].rsplit(" ", 1)[0] + "…"
        return LLMAnswer(text=f"{excerpt} [1]", cited=(1,))


class AnthropicLLM:
    """Claude pela API da Anthropic. Ativo só com ANTHROPIC_API_KEY; modelo em ANTHROPIC_MODEL.

    Usa o parâmetro `fallbacks` do servidor: se o modelo recusar por política, o pedido é
    repetido no modelo de recurso escolhido pela API, na mesma chamada.
    """

    def __init__(self, *, api_key: str = "", model: str = "", client: Any = None, max_tokens: int = 16000) -> None:
        if client is None:
            import anthropic  # opcional: só é necessário com chave configurada

            client = anthropic.Anthropic(api_key=api_key, timeout=60.0, max_retries=2)
        self.client = client
        self.model = model or settings.ANTHROPIC_MODEL
        self.max_tokens = max_tokens

    def answer(self, *, question: str, passages: list[Passage], context: FarmerContext) -> LLMAnswer:
        response = self.client.beta.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "medium"},
            system=SYSTEM_PROMPT,
            messages=[
                {"role": "user", "content": build_user_message(question=question, passages=passages, context=context)}
            ],
        )
        if response.stop_reason == "refusal":
            return LLMAnswer(text=rules.OFF_TOPIC_ANSWER, refused=True)
        text = "".join(block.text for block in response.content if block.type == "text").strip()
        if not text or OFF_TOPIC_MARKER in text:
            return LLMAnswer(text=rules.OFF_TOPIC_ANSWER, refused=True)
        return LLMAnswer(text=text, cited=rules.parse_citations(text, len(passages)))


def get_llm() -> LLMProvider:
    if settings.ANTHROPIC_API_KEY:
        return AnthropicLLM(api_key=settings.ANTHROPIC_API_KEY, model=settings.ANTHROPIC_MODEL)
    return FakeLLM()
