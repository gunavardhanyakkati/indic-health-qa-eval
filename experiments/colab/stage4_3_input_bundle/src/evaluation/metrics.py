"""Retrieval evaluation metrics with base_id-grouped bootstrap CIs."""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any, Sequence

import numpy as np

from src.retrieval.dense import RetrievedChunk


def is_chunk_relevant(chunk: RetrievedChunk | dict[str, Any], question: dict[str, Any]) -> bool:
    """A chunk is relevant if its doc_id matches and any source page overlaps evidence_pages."""
    if not question.get("answerable", False):
        return False
    c_doc = chunk.doc_id if isinstance(chunk, RetrievedChunk) else chunk["doc_id"]
    c_pages = (
        chunk.source_page_numbers
        if isinstance(chunk, RetrievedChunk)
        else chunk["source_page_numbers"]
    )
    if c_doc != question.get("doc_id"):
        return False
    return bool(set(c_pages) & set(question.get("evidence_pages", [])))


def recall_at_k(relevances: Sequence[bool], k: int) -> float:
    return 1.0 if any(relevances[:k]) else 0.0


def mrr_at_k(relevances: Sequence[bool], k: int | None = None) -> float:
    limit = len(relevances) if k is None else min(k, len(relevances))
    for idx in range(limit):
        if relevances[idx]:
            return 1.0 / (idx + 1)
    return 0.0


def ndcg_at_k(
    relevances: Sequence[bool],
    k: int = 10,
    total_relevant: int | None = None,
) -> float:
    """Binary-relevance nDCG@k with optional corpus-level IDCG normalization."""
    rels = [1.0 if r else 0.0 for r in relevances[:k]]
    retrieved_rel = int(sum(rels))
    if total_relevant is not None:
        if total_relevant < 0:
            raise ValueError(
                f"total_relevant must be non-negative, got {total_relevant}"
            )
        if total_relevant < retrieved_rel:
            raise ValueError(
                f"total_relevant ({total_relevant}) cannot be smaller than "
                f"retrieved relevant count ({retrieved_rel})"
            )
    if retrieved_rel == 0:
        return 0.0
    dcg = sum(rel / math.log2(idx + 2) for idx, rel in enumerate(rels))
    n_ideal = min(k, total_relevant) if total_relevant is not None else retrieved_rel
    idcg = sum(1.0 / math.log2(idx + 2) for idx in range(n_ideal))
    return dcg / idcg if idcg > 0 else 0.0


def score_query_results(
    question: dict[str, Any],
    retrieved: Sequence[RetrievedChunk | dict[str, Any]],
    latency_ms: float = 0.0,
    total_relevant: int | None = None,
) -> dict[str, Any]:
    """Compute per-query retrieval metrics."""
    rels = [is_chunk_relevant(c, question) for c in retrieved]
    return {
        "question_id": question["question_id"],
        "base_id": question["base_id"],
        "question_language": question["question_language"],
        "topic": question["topic"],
        "doc_id": question["doc_id"],
        "answerable": question["answerable"],
        "recall_at_1": recall_at_k(rels, 1),
        "recall_at_5": recall_at_k(rels, 5),
        "recall_at_10": recall_at_k(rels, 10),
        "mrr": mrr_at_k(rels, None),
        "ndcg_at_10": ndcg_at_k(rels, 10, total_relevant=total_relevant),
        "latency_ms": latency_ms,
    }


def aggregate_metrics(per_query: list[dict[str, Any]]) -> dict[str, float]:
    """Compute mean retrieval metrics over answerable queries."""
    ans = [r for r in per_query if r.get("answerable", False)]
    if not ans:
        return {
            "n_queries": 0,
            "recall_at_1": 0.0,
            "recall_at_5": 0.0,
            "recall_at_10": 0.0,
            "mrr": 0.0,
            "ndcg_at_10": 0.0,
            "mean_latency_ms": float(np.mean([r["latency_ms"] for r in per_query])) if per_query else 0.0,
        }
    return {
        "n_queries": len(ans),
        "recall_at_1": float(np.mean([r["recall_at_1"] for r in ans])),
        "recall_at_5": float(np.mean([r["recall_at_5"] for r in ans])),
        "recall_at_10": float(np.mean([r["recall_at_10"] for r in ans])),
        "mrr": float(np.mean([r["mrr"] for r in ans])),
        "ndcg_at_10": float(np.mean([r["ndcg_at_10"] for r in ans])),
        "mean_latency_ms": float(np.mean([r["latency_ms"] for r in per_query])),
    }


def grouped_bootstrap_ci(
    per_query: list[dict[str, Any]],
    metric: str = "recall_at_10",
    n_bootstrap: int = 1000,
    ci: float = 0.95,
    seed: int = 42,
) -> tuple[float, float, float]:
    """Cluster-bootstrap CI grouping language variants by base_id.

    Returns (mean, lower_bound, upper_bound).
    """
    ans = [r for r in per_query if r.get("answerable", False)]
    if not ans:
        return (0.0, 0.0, 0.0)

    by_base: dict[str, list[float]] = defaultdict(list)
    for r in ans:
        by_base[r["base_id"]].append(float(r[metric]))

    groups = list(by_base.values())
    n_groups = len(groups)
    rng = np.random.default_rng(seed)

    # Point estimate across all records
    point_est = float(np.mean([v for g in groups for v in g]))

    boot_means = np.empty(n_bootstrap, dtype=np.float64)
    for b in range(n_bootstrap):
        sampled_idx = rng.integers(0, n_groups, size=n_groups)
        vals = [v for i in sampled_idx for v in groups[i]]
        boot_means[b] = np.mean(vals)

    alpha = (1.0 - ci) / 2.0
    low = float(np.quantile(boot_means, alpha))
    high = float(np.quantile(boot_means, 1.0 - alpha))
    return (point_est, low, high)
