"""Internal knowledge search using TF-IDF.

TF-IDF runs locally, costs nothing, and gives the same results every time,
which makes it easy to test. An embedding model could replace it later
without changing the rest of the app.
"""

from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .loader import Chunk


@dataclass
class SearchResult:
    source: str
    text: str
    score: float


class KnowledgeSearch:
    def __init__(self, chunks: list[Chunk]):
        if not chunks:
            raise ValueError("Knowledge base is empty; nothing to search.")
        self.chunks = chunks
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        self.matrix = self.vectorizer.fit_transform(c.text for c in chunks)

    def search(self, query: str, top_k: int = 3, min_score: float = 0.0) -> list[SearchResult]:
        if not query.strip():
            return []
        scores = cosine_similarity(self.vectorizer.transform([query]), self.matrix)[0]
        ranked = sorted(zip(self.chunks, scores), key=lambda pair: pair[1], reverse=True)
        return [
            SearchResult(source=c.source, text=c.text, score=round(float(s), 3))
            for c, s in ranked[:top_k]
            if s >= min_score
        ]
