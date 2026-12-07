import pytest

from prep_assistant import config
from prep_assistant.brief import find_unsupported_figures, generate_brief
from prep_assistant.loader import DocumentError, list_clients, load_chunks, load_client, parse_markdown
from prep_assistant.search import KnowledgeSearch


@pytest.fixture(scope="module")
def search():
    return KnowledgeSearch(load_chunks(config.KB_DIR))


class FakeLLM:
    """Stands in for Gemini so tests run offline and give the same result every time."""

    def __init__(self, reply):
        self.reply = reply

    def generate(self, prompt):
        return self.reply


# --- loading ---------------------------------------------------------------

def test_client_file_parses_into_sections():
    doc = load_client("C-1001", config.CLIENTS_DIR)
    assert "Accounts" in doc.sections
    assert "Joint brokerage: $412,000" in doc.sections["Accounts"]


def test_missing_client_raises_clear_error():
    with pytest.raises(DocumentError, match="not found"):
        load_client("C-9999", config.CLIENTS_DIR)


def test_file_without_sections_is_rejected(tmp_path):
    bad = tmp_path / "bad.md"
    bad.write_text("just a line of text", encoding="utf-8")
    with pytest.raises(DocumentError, match="No '## ' sections"):
        parse_markdown(bad)


# --- search ----------------------------------------------------------------

def test_search_finds_withdrawal_policy(search):
    sources = [r.source for r in search.search("medical bill withdrawal")]
    assert any("client_communication.md" in s for s in sources)


def test_search_finds_ai_policy(search):
    top = search.search("can I upload client data to an AI tool", top_k=1)[0]
    assert top.source.startswith("ai_use_policy.md")


def test_empty_query_returns_nothing(search):
    assert search.search("   ") == []


# --- fact check ------------------------------------------------------------

SOURCE = "Joint brokerage: $412,000. Next meeting: 2027-03-12. Age 58."


def test_copied_figures_pass():
    assert find_unsupported_figures("Brokerage is $412,000; meeting 2027-03-12; age 58.", SOURCE) == []


def test_invented_figure_is_flagged():
    assert find_unsupported_figures("Brokerage is $450,000.", SOURCE) == ["450000"]


def test_wrong_date_is_flagged():
    assert find_unsupported_figures("Meeting on 2027-03-15.", SOURCE) == ["2027-03-15"]


def test_list_numbering_is_ignored():
    assert find_unsupported_figures("1. Review accounts\n2. Discuss goals", SOURCE) == []


# --- brief generation ------------------------------------------------------

@pytest.mark.parametrize("client_id", list_clients(config.CLIENTS_DIR))
def test_offline_brief_always_passes_fact_check(client_id, search):
    result = generate_brief(load_client(client_id, config.CLIENTS_DIR), search, llm=None)
    assert result.mode == "offline"
    assert result.passed_fact_check, result.unsupported_figures


def test_hallucinated_total_is_caught(search):
    client = load_client("C-1001", config.CLIENTS_DIR)
    llm = FakeLLM("## Snapshot\nTotal assets are $1,353,000 [Accounts]")
    result = generate_brief(client, search, llm)
    assert result.mode == "gemini"
    assert "1353000" in result.unsupported_figures


def test_falls_back_when_ai_fails(search):
    client = load_client("C-1002", config.CLIENTS_DIR)
    result = generate_brief(client, search, FakeLLM(None))
    assert result.mode == "offline-fallback"
    assert "$90,000" in result.text
