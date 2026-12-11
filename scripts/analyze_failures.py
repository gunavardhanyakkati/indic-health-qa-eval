"""Inspect worst-performing queries and summarize results for Phase 10 reports."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT_DIR / "experiments" / "results"
QUESTIONS_PATH = ROOT_DIR / "data" / "eval" / "questions.jsonl"


def main() -> None:
    summary_csv = RESULTS_DIR / "benchmark_summary.csv"
    df = pd.read_csv(summary_csv)
    cols = [
        "experiment",
        "recall_at_1",
        "recall_at_5",
        "recall_at_10",
        "r10_ci_low",
        "r10_ci_high",
        "mrr",
        "ndcg_at_10",
        "en_r10",
        "hi_r10",
        "te_r10",
        "hinglish_r10",
        "mean_latency_ms",
    ]
    print("=== BENCHMARK SUMMARY ===")
    print(df[cols].to_string(index=False))

    q_by_id = {
        q["question_id"]: q
        for q in (json.loads(l) for l in open(QUESTIONS_PATH, encoding="utf-8") if l.strip())
    }

    # Inspect failures in rq5_e2e_rag_extractive_safe and rq4_hybrid_rrf_ft512
    for exp_name in ("rq4_hybrid_rrf_ft512", "rq3_bm25_ft512_oracle_en", "rq5_e2e_rag_extractive_safe"):
        p = RESULTS_DIR / f"{exp_name}_per_query.jsonl"
        if not p.exists():
            continue
        rows = [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
        failures = [
            r
            for r in rows
            if (r["answerable"] and r["recall_at_10"] == 0.0)
            or (not r["answerable"] and r.get("abstained") is False)
        ]
        print(f"\n=== FAILURES in {exp_name}: {len(failures)} / {len(rows)} ===")
        for r in failures[:15]:
            q = q_by_id[r["question_id"]]
            print(
                f"  - {r['question_id']} ({r['question_language']}, {r['topic']}, "
                f"doc={r['doc_id']}, pages={q['evidence_pages']}): {q['question'][:80]}"
            )


if __name__ == "__main__":
    main()
