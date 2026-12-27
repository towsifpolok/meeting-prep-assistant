"""Score meeting briefs against expected facts.

For each client, checks that the brief:
  1. mentions every required fact (completeness)
  2. contains no figures missing from the sources (accuracy)
  3. pulled in the expected firm policy (retrieval)

Usage:
    python eval/run_eval.py            # offline mode
    python eval/run_eval.py --live     # uses Gemini (needs GEMINI_API_KEY)
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from prep_assistant import config  # noqa: E402
from prep_assistant.brief import generate_brief  # noqa: E402
from prep_assistant.llm import get_client  # noqa: E402
from prep_assistant.loader import load_chunks, load_client  # noqa: E402
from prep_assistant.semantic_search import get_search  # noqa: E402

HERE = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()

    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    search = get_search(load_chunks(config.KB_DIR), offline=not args.live)
    llm = get_client(offline=not args.live)

    rows, passed = [], 0
    for case in cases:
        result = generate_brief(load_client(case["client_id"], config.CLIENTS_DIR), search, llm)
        text = result.text.lower()
        missing = [f for f in case["must_include"] if f.lower() not in text]
        found = len(case["must_include"]) - len(missing)
        retrieval_ok = any(case["expected_policy"] in p.source for p in result.policies)
        ok = not missing and result.passed_fact_check and retrieval_ok
        passed += ok
        rows.append(
            f"| {case['client_id']} | {result.mode} | {found}/{len(case['must_include'])}"
            f"{' (missing: ' + ', '.join(missing) + ')' if missing else ''} | "
            f"{'pass' if result.passed_fact_check else 'FAIL: ' + ', '.join(result.unsupported_figures)} | "
            f"{'pass' if retrieval_ok else 'FAIL'} | {'PASS' if ok else 'FAIL'} |"
        )

    report = "\n".join([
        f"# Evaluation Results ({datetime.now():%Y-%m-%d %H:%M})",
        "",
        f"Mode: {'live (Gemini ' + config.GEMINI_MODEL + ')' if args.live else 'offline'}",
        f"Policy search: {search.mode}",
        f"Overall: {passed}/{len(cases)} cases passed",
        "",
        "| Client | Mode | Required facts | Fact check | Policy retrieval | Result |",
        "|---|---|---|---|---|---|",
        *rows,
    ])
    out = HERE / ("results_live.md" if args.live else "results_offline.md")
    out.write_text(report + "\n", encoding="utf-8")
    print(report)
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
