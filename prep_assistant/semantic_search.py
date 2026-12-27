"""Meaning-based policy search built with LangChain.

Keyword search misses a question that uses different words than the policy.
Embeddings turn text into lists of numbers where similar meanings sit close
together, so "call someone back" can still find "Return client calls".
"""

import logging

from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore

from . import config
from .loader import Chunk
from .search import KnowledgeSearch, SearchResult

log = logging.getLogger(__name__)


class SemanticSearch:
    """Same search() method as KnowledgeSearch, so the rest of the app doesn't change."""

    def __init__(self, chunks: list[Chunk], embeddings):
        if not chunks:
            raise ValueError("Knowledge base is empty; nothing to search.")
        docs = [Document(page_content=c.text, metadata={"source": c.source}) for c in chunks]
        self.store = InMemoryVectorStore.from_documents(docs, embeddings)

    def search(self, query: str, top_k: int = 3, min_score: float = 0.0) -> list[SearchResult]:
        if not query.strip():
            return []
        hits = self.store.similarity_search_with_score(query, k=top_k)
        return [
            SearchResult(source=d.metadata["source"], text=d.page_content, score=round(float(s), 3))
            for d, s in hits
            if s >= min_score
        ]


class PolicySearch:
    """Uses semantic search when it works and keyword search when it doesn't."""

    def __init__(self, keyword: KnowledgeSearch, semantic: SemanticSearch | None = None):
        self.keyword = keyword
        self.semantic = semantic

    @property
    def mode(self) -> str:
        return "semantic" if self.semantic else "keyword"

    def search(self, query: str, top_k: int = 3, min_score: float | None = None) -> list[SearchResult]:
        """Leave min_score empty to use the right cutoff for whichever search runs."""
        if self.semantic:
            cutoff = config.MIN_SEMANTIC_SCORE if min_score is None else min_score
            try:
                return self.semantic.search(query, top_k, cutoff)
            except Exception as exc:  # network, quota, auth
                log.warning("Semantic search failed (%s); using keyword search.", exc)
                self.semantic = None  # stay on keyword search for the rest of this run
        cutoff = config.MIN_SEARCH_SCORE if min_score is None else min_score
        return self.keyword.search(query, top_k, cutoff)


def make_embeddings():
    # Imported here so offline mode works without loading the Gemini package.
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    return GoogleGenerativeAIEmbeddings(model=config.EMBEDDING_MODEL, api_key=config.GEMINI_API_KEY)


def get_search(chunks: list[Chunk], offline: bool = False) -> PolicySearch:
    """Build the policy search. Falls back to keyword search if Gemini is unavailable."""
    keyword = KnowledgeSearch(chunks)
    if offline:
        return PolicySearch(keyword)
    if not config.GEMINI_API_KEY:
        log.warning("GEMINI_API_KEY not set; using keyword search.")
        return PolicySearch(keyword)
    try:
        return PolicySearch(keyword, SemanticSearch(chunks, make_embeddings()))
    except Exception as exc:
        log.warning("Could not start semantic search (%s); using keyword search.", exc)
        return PolicySearch(keyword)
