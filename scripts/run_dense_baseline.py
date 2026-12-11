"""Run dense retrieval baseline and report metrics by language."""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.embeddings import build_embedder
from src.evaluation import aggregate_metrics, grouped_bootstrap_ci, score_query_results
from src.retrieval import DenseFaissRetriever

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run dense retrieval baseline.")
    parser.add_argument(
        "--chunks",
        type=Path,
        default=ROOT_DIR / "data" / "processed" / "chunks_fixed_token_512.jsonl",
    )
    parser.add_argument(
        "--questions",
        type=Path,
        default=ROOT_DIR / "data" / "eval" / "questions.jsonl",
    )
    parser.add_argument("--model", default="hashing-ngram-768")
    parser.add_argument("--top-k", type=int, default=10)
    parser.add_argument("--save-index", type=Path, default=None)
    args = parser.parse_args()

    chunks = [json.loads(l) for l in open(args.chunks, encoding="utf-8") if l.strip()]
    questions = [json.loads(l) for l in open(args.questions, encoding="utf-8") if l.strip()]

    embedder = build_embedder(args.model)
    retriever = DenseFaissRetriever.build(chunks, embedder)
    if args.save_index:
        retriever.save(args.save_index)

    per_query = []
    for q in questions:
        t0 = time.perf_counter()
        hits = retriever.retrieve(q["question"], top_k=args.top_k)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        per_query.append(score_query_results(q, hits, latency_ms=dt_ms))

    overall = aggregate_metrics(per_query)
    mean_r10, lo_r10, hi_r10 = grouped_bootstrap_ci(per_query, "recall_at_10")
    logger.info(
        "Overall (%s): R@1=%.3f R@5=%.3f R@10=%.3f [95%% CI %.3f-%.3f] MRR=%.3f nDCG@10=%.3f (%.2f ms/q)",
        args.model,
        overall["recall_at_1"],
        overall["recall_at_5"],
        overall["recall_at_10"],
        lo_r10,
        hi_r10,
        overall["mrr"],
        overall["ndcg_at_10"],
        overall["mean_latency_ms"],
    )

    by_lang = defaultdict(list)
    for row in per_query:
        by_lang[row["question_language"]].append(row)
    for lang in ("en", "hi", "te", "hinglish"):
        m = aggregate_metrics(by_lang[lang])
        print(
            f"  [{lang:8s}] n={m['n_queries']} R@1={m['recall_at_1']:.3f} "
            f"R@5={m['recall_at_5']:.3f} R@10={m['recall_at_10']:.3f} "
            f"MRR={m['mrr']:.3f} nDCG@10={m['ndcg_at_10']:.3f}"
        )


if __name__ == "__main__":
    main()
