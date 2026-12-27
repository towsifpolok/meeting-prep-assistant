"""Compare keyword search with LangChain semantic search on the same questions.

The practice questions choose each search's score cutoff. The test questions are
only used for the final score, so the cutoff is never tuned on the test.

Usage:
    python eval/compare_search.py            # needs GEMINI_API_KEY
"""

import json
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from prep_assistant import config  # noqa: E402
from prep_assistant.loader import load_chunks  # noqa: E402
from prep_assistant.search import KnowledgeSearch  # noqa: E402
from prep_assistant.semantic_search import SemanticSearch, make_embeddings  # noqa: E402

HERE = Path(__file__).resolve().parent
README = HERE.parent / "README.md"
START, END = "<!-- search-results:start -->", "<!-- search-results:end -->"
TYPES = ["policy words", "reworded", "not covered"]


def rank(engine, cases: list[dict], pause: float = 0.0) -> list[list[tuple[str, float]]]:
    """Top 3 sections and scores for each question, before any cutoff."""
    ranked = []
    for case in cases:
        for attempt in range(4):
            try:
                hits = engine.search(case["question"], top_k=3, min_score=-1.0)
                break
            except Exception:  # usually a free tier rate limit
                if attempt == 3:
                    raise
                print("  Gemini asked us to slow down; waiting 20 seconds...")
                time.sleep(20)
        ranked.append([(h.source.split("#")[-1], h.score) for h in hits])
        time.sleep(pause)
    return ranked


def is_correct(case: dict, hits: list[tuple[str, float]], cutoff: float) -> bool:
    kept = [section for section, score in hits if score >= cutoff]
    if not case["expected"]:
        return not kept  # nothing should come back
    return any(section in case["expected"] for section in kept)


def choose_cutoff(cases: list[dict], ranked: list) -> float:
    """Pick the cutoff that gets the most practice questions right."""
    scores = sorted({score for hits in ranked for _, score in hits})
    options = [scores[0] - 0.01] + [(a + b) / 2 for a, b in zip(scores, scores[1:])] + [scores[-1] + 0.01]
    totals = [sum(is_correct(c, h, option) for c, h in zip(cases, ranked)) for option in options]
    best = [option for option, total in zip(options, totals) if total == max(totals)]
    return round(best[len(best) // 2], 3)


def summarize(cases: list[dict], ranked: list, cutoff: float) -> dict:
    row = {}
    for kind in TYPES:
        group = [is_correct(c, h, cutoff) for c, h in zip(cases, ranked) if c["type"] == kind]
        row[kind] = f"{sum(group)}/{len(group)}"
    answerable = [(c, h) for c, h in zip(cases, ranked) if c["expected"]]
    first = sum(bool(h) and h[0][0] in c["expected"] and h[0][1] >= cutoff for c, h in answerable)
    row["first"] = f"{first}/{len(answerable)}"
    row["total"] = f"{sum(is_correct(c, h, cutoff) for c, h in zip(cases, ranked))}/{len(cases)}"
    return row


def main() -> int:
    if not config.GEMINI_API_KEY:
        print("Add GEMINI_API_KEY to .env first.", file=sys.stderr)
        return 2

    data = json.loads((HERE / "search_cases.json").read_text(encoding="utf-8"))
    practice, test = data["practice"], data["test"]
    chunks = load_chunks(config.KB_DIR)
    keyword = KnowledgeSearch(chunks)

    print("Building the semantic index...")
    semantic = SemanticSearch(chunks, make_embeddings())

    print("Running practice questions...")
    kw_cutoff = choose_cutoff(practice, rank(keyword, practice))
    sem_cutoff = choose_cutoff(practice, rank(semantic, practice, pause=0.7))

    print("Running test questions...")
    kw, sem = rank(keyword, test), rank(semantic, test, pause=0.7)
    runs = [
        ("Keyword, original cutoff", kw, config.MIN_SEARCH_SCORE),
        ("Keyword, tuned cutoff", kw, kw_cutoff),
        ("Semantic, tuned cutoff", sem, sem_cutoff),
    ]

    table = [
        "| Search | Cutoff | Policy words | Reworded | Not covered | Right policy first | Total correct |",
        "|---|---|---|---|---|---|---|",
    ]
    for name, ranked, cutoff in runs:
        r = summarize(test, ranked, cutoff)
        table.append(f"| {name} | {cutoff} | {r['policy words']} | {r['reworded']} | "
                     f"{r['not covered']} | {r['first']} | {r['total']} |")

    details = ["| Question | Should find | Keyword (tuned) | Semantic (tuned) |", "|---|---|---|---|"]

    def cell(case, hits, cutoff):
        kept = [f"{section} {score}" for section, score in hits if score >= cutoff]
        mark = "PASS" if is_correct(case, hits, cutoff) else "**MISS**"
        return f"{mark}: {', '.join(kept) or 'nothing'}"

    for case, k, s in zip(test, kw, sem):
        details.append(f"| {case['question']} | {' or '.join(case['expected']) or 'nothing'} | "
                       f"{cell(case, k, kw_cutoff)} | {cell(case, s, sem_cutoff)} |")

    report = "\n".join([
        f"# Search Comparison ({datetime.now():%Y-%m-%d %H:%M})", "",
        f"Embedding model: {config.EMBEDDING_MODEL}", "",
        *table, "",
        "A covered question is correct when the right section is in the top 3 results above the cutoff. "
        "A question the policies don't cover is correct when nothing comes back.", "",
        f"Cutoffs were chosen with {len(practice)} separate practice questions.", "",
        "## Every test question", "", *details,
    ])
    (HERE / "results_search.md").write_text(report + "\n", encoding="utf-8")

    readme = README.read_text(encoding="utf-8")
    if START in readme and END in readme:
        before, rest = readme.split(START, 1)
        after = rest.split(END, 1)[1]
        README.write_text(before + START + "\n" + "\n".join(table) + "\n" + END + after, encoding="utf-8")

    print("\n" + report)
    if abs(sem_cutoff - config.MIN_SEMANTIC_SCORE) > 0.0005:
        print(f"\nNEXT STEP: set the MIN_SEMANTIC_SCORE default in prep_assistant/config.py and .env.example to {sem_cutoff}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
