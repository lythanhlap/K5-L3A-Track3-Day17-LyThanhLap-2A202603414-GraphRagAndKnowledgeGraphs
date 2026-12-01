"""Checkpoint 2 — compare fixed vs heading chunking on gold-page hit@k (no LLM calls).

    python -m tools.cmp_chunk            # top-6, all questions with gold pages
    python -m tools.cmp_chunk --k 10

Prints one row per question (fraction of gold pages found in the top-k chunks' pages)
and the mean per strategy, as a markdown table you can paste into REPORT.md §2.
Needs Part 2 (heading_chunks, BM25.scores) implemented.
"""
from __future__ import annotations

import argparse
import json

from kb import config
from kb.chunking import build_chunks
from kb.retriever import get_retriever

STRATEGIES = ("fixed", "heading")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=6)
    args = ap.parse_args()

    for s in STRATEGIES:
        chunks = build_chunks(s)
        sizes = sorted(len(c["text"]) for c in chunks)
        print(f"{s:8s} {len(chunks):5d} chunks, median {sizes[len(sizes) // 2]} chars")
    print()

    qs = [q for q in json.loads((config.DATA / "questions.json").read_text(encoding="utf-8")) if q["gold_pages"]]
    print(f"| id | type | gold pages | fixed top-{args.k} | heading top-{args.k} |")
    print("|---|---|---|---|---|")
    totals = {s: 0.0 for s in STRATEGIES}
    for q in qs:
        cells = []
        for s in STRATEGIES:
            slugs = {h["slug"] for h in get_retriever(s).search(q["question"], args.k)}
            hit = sum(g in slugs for g in q["gold_pages"]) / len(q["gold_pages"])
            totals[s] += hit
            cells.append(f"{hit:.2f}")
        print(f"| {q['id']} | {q['type']} | {', '.join(q['gold_pages'])} | {cells[0]} | {cells[1]} |")
    print("| **mean** | | | " + " | ".join(f"**{100 * totals[s] / len(qs):.0f}%**" for s in STRATEGIES) + " |")


if __name__ == "__main__":
    main()
