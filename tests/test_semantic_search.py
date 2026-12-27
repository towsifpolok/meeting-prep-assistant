"""Tests for the LangChain search. They use stand-in embeddings, so no API key is needed."""

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

from prep_assistant import config
from prep_assistant.brief import generate_brief, render
from prep_assistant.llm import GeminiClient
from prep_assistant.loader import load_chunks, load_client
from prep_assistant.search import KnowledgeSearch
from prep_assistant.semantic_search import PolicySearch, SemanticSearch, get_search


class BrokenSearch:
    def search(self, *args):
        raise RuntimeError("quota exceeded")


@pytest.fixture(scope="module")
def chunks():
    return load_chunks(config.KB_DIR)


@pytest.fixture(scope="module")
def semantic(chunks):
    return SemanticSearch(chunks, DeterministicFakeEmbedding(size=128))


def test_exact_match_comes_first(chunks, semantic):
    top = semantic.search(chunks[3].text, top_k=1)[0]
    assert top.source == chunks[3].source
    assert top.score == pytest.approx(1.0, abs=0.01)


def test_empty_question_returns_nothing(semantic):
    assert semantic.search("   ") == []


def test_cutoff_removes_weak_matches(chunks, semantic):
    assert len(semantic.search(chunks[0].text, top_k=5, min_score=0.99)) == 1


def test_empty_knowledge_base_is_rejected():
    with pytest.raises(ValueError):
        SemanticSearch([], DeterministicFakeEmbedding(size=8))


def test_falls_back_to_keyword_when_gemini_fails(chunks):
    search = PolicySearch(KnowledgeSearch(chunks), BrokenSearch())
    assert search.mode == "semantic"
    results = search.search("medical bill withdrawal")
    assert any("client_communication.md" in r.source for r in results)
    assert search.mode == "keyword"


def test_no_api_key_uses_keyword_search(chunks, monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", "")
    assert get_search(chunks).mode == "keyword"


def test_offline_never_contacts_gemini(chunks, monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", "fake-key")
    assert get_search(chunks, offline=True).mode == "keyword"


def test_brief_records_which_search_ran(chunks, semantic):
    client = load_client("C-1003", config.CLIENTS_DIR)
    result = generate_brief(client, PolicySearch(KnowledgeSearch(chunks), semantic))
    assert result.passed_fact_check
    assert "Policy search: semantic" in render(result)


def test_gemini_client_returns_none_when_every_try_fails(monkeypatch):
    class BrokenChain:
        def invoke(self, prompt):
            raise RuntimeError("model not found")

    monkeypatch.setattr("prep_assistant.llm.time.sleep", lambda seconds: None)
    client = GeminiClient("fake-key", "fake-model")
    client.chain = BrokenChain()
    assert client.generate("hello") is None
