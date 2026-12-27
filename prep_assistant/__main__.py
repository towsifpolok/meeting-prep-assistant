"""Command line interface.

Examples:
    python -m prep_assistant list
    python -m prep_assistant search "withdrawal for a medical bill"
    python -m prep_assistant brief C-1001
    python -m prep_assistant brief --all --offline
"""

import argparse
import logging
import sys

from . import config
from .brief import generate_brief, render
from .llm import get_client
from .loader import DocumentError, list_clients, load_chunks, load_client
from .semantic_search import get_search


def cmd_list(_args) -> int:
    for client_id in list_clients(config.CLIENTS_DIR):
        print(client_id)
    return 0


def cmd_search(args) -> int:
    search = get_search(load_chunks(config.KB_DIR), offline=args.offline)
    results = search.search(args.query, top_k=args.top)
    print(f"Search mode: {search.mode}\n")
    if not results:
        print("No relevant policy found. Check with the Director of Operations.")
        return 1
    for r in results:
        print(f"[{r.score:.3f}] {r.source}\n    {r.text}\n")
    return 0


def cmd_brief(args) -> int:
    ids = list_clients(config.CLIENTS_DIR) if args.all else args.client_ids
    if not ids:
        print("Give a client ID or use --all.", file=sys.stderr)
        return 2

    search = get_search(load_chunks(config.KB_DIR), offline=args.offline)
    llm = get_client(offline=args.offline)
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    failures = 0
    for client_id in ids:
        try:
            result = generate_brief(load_client(client_id, config.CLIENTS_DIR), search, llm)
        except DocumentError as exc:
            print(f"{client_id}: SKIPPED - {exc}", file=sys.stderr)
            failures += 1
            continue
        out = config.OUTPUT_DIR / f"{client_id}_brief.md"
        out.write_text(render(result), encoding="utf-8")
        status = "OK" if result.passed_fact_check else "REVIEW: unsupported figures"
        print(f"{client_id}: {status} (mode={result.mode}) -> {out}")
        failures += 0 if result.passed_fact_check else 1
    return 1 if failures else 0


def main() -> int:
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(prog="prep_assistant", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="List client files").set_defaults(func=cmd_list)

    p_search = sub.add_parser("search", help="Search firm policies")
    p_search.add_argument("query")
    p_search.add_argument("--top", type=int, default=3)
    p_search.add_argument("--offline", action="store_true", help="Use keyword search only")
    p_search.set_defaults(func=cmd_search)

    p_brief = sub.add_parser("brief", help="Generate meeting briefs")
    p_brief.add_argument("client_ids", nargs="*")
    p_brief.add_argument("--all", action="store_true", help="Run for every client file")
    p_brief.add_argument("--offline", action="store_true", help="Skip the AI and copy from source only")
    p_brief.set_defaults(func=cmd_brief)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
