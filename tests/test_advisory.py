from datetime import timedelta
from types import SimpleNamespace

import pytest
from django.core.management import CommandError, call_command
from django.db import IntegrityError, connection, transaction
from django.utils import timezone

from apps.advisory.application import services
from apps.advisory.domain import rules
from apps.advisory.domain.ports import FarmerContext, LLMProvider, Passage, Retriever
from apps.advisory.infrastructure import llm as llm_mod
from apps.advisory.infrastructure.llm import AnthropicLLM, FakeLLM, build_user_message
from apps.advisory.infrastructure.retrievers import KeywordRetriever, PostgresFullTextRetriever, get_retriever
from apps.advisory.models import Conversation, KnowledgeDocument, Message
from apps.seasons.models import Season
from tests.conftest import auth

pytestmark = pytest.mark.django_db
ASK = "/api/v1/advisory/ask/"

# Textos fictícios só para testar o mecanismo (não é conteúdo agronómico da plataforma).
DOC_A = "Documento de teste alfa. A palavra zebracultura aparece aqui para o teste de pesquisa."
DOC_B = "Documento de teste beta sobre armazenagem fictícia de grão no celeiro de ensaio."


@pytest.fixture
def knowledge(db):
    a, _ = services.ingest_document(title="Ficha alfa", text=DOC_A, source="Fonte de ensaio", validated_by="Eng. Teste")
    b, _ = services.ingest_document(title="Ficha beta", text=DOC_B, source="Fonte de ensaio", validated_by="Eng. Teste")
    draft, _ = services.ingest_document(title="Rascunho", text="zebracultura rascunho não validado", source="X")
    return a, b, draft


def test_answer_cites_validated_sources_prd_13_1(api, farmer, knowledge):
    auth(api, farmer)
    r = api.post(ASK, {"question": "O que diz sobre zebracultura?"}, format="json")
    assert r.status_code == 200, r.content
    answer = r.json()["answer"]
    assert answer["refused"] is False and "zebracultura" in answer["content"]
    assert [c["title"] for c in answer["citations"]] == ["Ficha alfa"]
    assert answer["citations"][0]["source"] == "Fonte de ensaio"


def test_no_relevant_excerpt_refuses_and_suggests_technician_prd_13_1(api, farmer, knowledge):
    auth(api, farmer)
    answer = api.post(ASK, {"question": "Quanto custa um telemóvel?"}, format="json").json()["answer"]
    assert answer["refused"] is True and answer["citations"] == []
    assert "não tenho fonte validada" in answer["content"].lower() and "técnico" in answer["content"]


def test_draft_documents_never_used_prd_13_2(knowledge):
    a, b, draft = knowledge
    assert draft.status == "draft"
    passages = KeywordRetriever().search("zebracultura rascunho")
    assert {p.document_id for p in passages} == {str(a.id)}


def test_validated_document_requires_author_and_date_prd_13_2(knowledge):
    with pytest.raises(IntegrityError), transaction.atomic():
        KnowledgeDocument.objects.create(title="x", source="y", content_hash="h", status="validated")


def test_conversations_isolated_and_continued_prd_13_3(api, farmer, other_farmer, knowledge):
    auth(api, farmer)
    cid = api.post(ASK, {"question": "zebracultura?"}, format="json").json()["conversation"]
    r = api.post(ASK, {"question": "e o celeiro de ensaio?", "conversation": cid}, format="json")
    assert r.json()["conversation"] == cid
    detail = api.get(f"/api/v1/advisory/conversations/{cid}/").json()
    assert [m["role"] for m in detail["messages"]] == ["user", "assistant", "user", "assistant"]
    auth(api, other_farmer)
    assert api.get(f"/api/v1/advisory/conversations/{cid}/").status_code == 404
    assert api.get("/api/v1/advisory/conversations/").json()["count"] == 0
    assert api.post(ASK, {"question": "x", "conversation": cid}, format="json").status_code == 404


def test_rate_limit_30_per_hour_prd_13_4(api, farmer, knowledge):
    conv = Conversation.objects.create(user=farmer, title="t")
    Message.objects.bulk_create(Message(conversation=conv, role="user", content="q") for _ in range(30))
    auth(api, farmer)
    r = api.post(ASK, {"question": "zebracultura?"}, format="json")
    assert r.status_code == 429 and r.json()["code"] == "assistant_rate_limited"
    Message.objects.update(created_at=timezone.now() - timedelta(hours=2))
    assert api.post(ASK, {"question": "zebracultura?"}, format="json").status_code == 200


def test_ask_requires_auth_and_question(api, farmer):
    assert api.post(ASK, {"question": "x"}, format="json").status_code == 401
    auth(api, farmer)
    assert api.post(ASK, {}, format="json").status_code == 400
    assert api.post(ASK, {"question": "   "}, format="json").status_code == 400


def test_llm_failure_falls_back_to_extractive(farmer, knowledge):
    class Broken:
        def answer(self, **kw):
            raise ConnectionError("rede")

    reply = services.ask(user=farmer, question="zebracultura", llm=Broken())
    assert reply.refused is False and reply.citations[0]["title"] == "Ficha alfa"


def test_off_topic_refusal_has_no_citations(farmer, knowledge):
    class OffTopic:
        def answer(self, **kw):
            from apps.advisory.domain.ports import LLMAnswer

            return LLMAnswer(text=rules.OFF_TOPIC_ANSWER, refused=True)

    reply = services.ask(user=farmer, question="zebracultura e futebol", llm=OffTopic())
    assert reply.refused and reply.citations == []


def test_farmer_context_has_crops_and_province(farmer, plot, maize, huambo):
    Season.objects.create(plot=plot, crop=maize, status="active")
    farmer.province = huambo
    farmer.save()
    assert services.farmer_context(farmer) == FarmerContext(province="Huambo", crops=("Milho",))


# ---------- adaptador Anthropic com cliente simulado ----------


class FakeAnthropic:
    def __init__(self, text="Resposta [1].", stop_reason="end_turn"):
        self.calls = []
        self.response = SimpleNamespace(
            stop_reason=stop_reason,
            content=[SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=text)],
        )
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        return self.response


PASSAGES = [
    Passage("c1", "d1", "Ficha alfa", "Fonte", "texto alfa", 1.0),
    Passage("c2", "d2", "Ficha beta", "Fonte", "texto beta", 0.5),
]


def test_anthropic_adapter_request_and_citations():
    client = FakeAnthropic(text="Primeiro [2], depois [1] e [9].")
    adapter = AnthropicLLM(client=client, model="claude-opus-5-5")
    assert isinstance(adapter, LLMProvider)
    out = adapter.answer(question="Pergunta?", passages=PASSAGES, context=FarmerContext("Huambo", ("Milho",)))
    assert out.cited == (2, 1) and not out.refused
    call = client.calls[0]
    assert call["model"] == "claude-opus-5-5" and call["fallbacks"] == "default"
    assert "Responde só com base nos excertos" in call["system"]
    content = call["messages"][0]["content"]
    assert "[1] Ficha alfa — Fonte" in content and "Culturas em curso: Milho" in content


@pytest.mark.parametrize("text,stop", [("FORA_DO_AMBITO", "end_turn"), ("", "end_turn"), ("x", "refusal")])
def test_anthropic_adapter_refusals(text, stop):
    out = AnthropicLLM(client=FakeAnthropic(text=text, stop_reason=stop)).answer(
        question="q", passages=PASSAGES, context=FarmerContext()
    )
    assert out.refused and out.text == rules.OFF_TOPIC_ANSWER


def test_llm_factory(settings, monkeypatch):
    assert isinstance(llm_mod.get_llm(), FakeLLM)
    settings.ANTHROPIC_API_KEY = "sk-test"
    monkeypatch.setattr(llm_mod, "AnthropicLLM", lambda **kw: ("anthropic", kw["model"]))
    assert llm_mod.get_llm() == ("anthropic", "claude-opus-5-5")


def test_fake_llm_and_prompt_without_profile():
    assert FakeLLM().answer(question="q", passages=[], context=FarmerContext()).refused
    long = Passage("c", "d", "T", "S", "palavra " * 200, 1.0)
    assert FakeLLM().answer(question="q", passages=[long], context=FarmerContext()).text.endswith("… [1]")
    assert "Sem dados de exploração." in build_user_message(question="q", passages=[long], context=FarmerContext())


# ---------- domínio ----------


def test_chunking_bm25_and_citation_parsing():
    text = "Parágrafo um curto.\n\n" + "Frase longa de teste. " * 80 + "\n\nÚltimo parágrafo."
    chunks = rules.chunk_text(text, max_chars=300)
    assert all(len(c) <= 300 for c in chunks) and chunks[0].startswith("Parágrafo um")
    scores = rules.bm25_scores("celeiro ensaio", [DOC_A, DOC_B])
    assert scores[1] > scores[0] == 0
    assert rules.bm25_scores("de a o", [DOC_A]) == [0.0]
    assert rules.tokenize("Rega à Mão, não já") == ["rega", "mao"]
    assert rules.parse_citations("[1] [1] [3] [0]", 2) == (1,)


# ---------- ingestão ----------


def _pdf_bytes(text: str) -> bytes:
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = b"%PDF-1.4\n", []
    for i, obj in enumerate(objs, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return out


def test_ingest_command_md_txt_pdf_idempotent(tmp_path, capsys):
    (tmp_path / "ficha-um.md").write_text("# Teste\n\nConteudo de ensaio quimera.", encoding="utf-8")
    (tmp_path / "ficha_dois.txt").write_text("Outro ensaio fictício.", encoding="utf-8")
    (tmp_path / "ficha3.pdf").write_bytes(_pdf_bytes("Ensaio em PDF xilofone"))
    (tmp_path / "vazio.txt").write_text("   ", encoding="utf-8")
    (tmp_path / "ignorado.docx").write_text("x", encoding="utf-8")
    call_command("ingest_knowledge", str(tmp_path), "--fonte", "Fonte de ensaio")
    assert KnowledgeDocument.objects.filter(status="draft").count() == 3
    assert "xilofone" in KnowledgeDocument.objects.get(original_filename="ficha3.pdf").chunks.get().text
    call_command("ingest_knowledge", str(tmp_path), "--fonte", "Fonte de ensaio", "--validado-por", "Eng. X")
    assert "já existentes: 3" in capsys.readouterr().out
    with pytest.raises(CommandError):
        call_command("ingest_knowledge", str(tmp_path / "nao-existe"), "--fonte", "x")


def test_retriever_factory(settings):
    assert isinstance(get_retriever(), Retriever)
    settings.ADVISORY_RETRIEVER = "apps.advisory.domain.rules.tokenize"
    with pytest.raises(TypeError):
        get_retriever()


@pytest.mark.skipif(connection.vendor != "postgresql", reason="Pesquisa de texto integral só existe em PostgreSQL")
def test_postgres_full_text_retriever(knowledge):
    a, _, _ = knowledge
    passages = PostgresFullTextRetriever().search("celeiro")
    assert passages and passages[0].title == "Ficha beta"
