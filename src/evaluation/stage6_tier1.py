"""Stage 6 Milestone D: Tier-1 automated evaluation for the 684 condition rows.

Computes deterministic citation, abstention (separating dataset answerability from
retrieved-context sufficiency), script-consistency heuristic, conservative safety
screening, and operational metrics without inventing semantic/faithfulness scores.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import Any, Sequence

import numpy as np

from src.evaluation.generation_metrics import DOSAGE_CLAIM_RE
from src.evaluation.metrics import is_chunk_relevant
from src.generation.rag_generator import detect_abstention
from src.generation.stage6_pilot import compute_citation_metrics, compute_script_consistency

MAX_NEW_TOKENS_CAP = 512
_WHITESPACE_RE = re.compile(r"\S+")


def score_tier1_condition_row(
    cond_row: dict[str, Any],
    question_ref: dict[str, Any],
    top5_chunks: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    """Score a single Stage 6 condition row using Tier-1 deterministic metrics."""
    answer = str(cond_row.get("answer", ""))
    lang = str(cond_row["lang"])
    dataset_answerable = bool(question_ref.get("answerable", False))
    abstained = detect_abstention(answer)

    # Separate dataset answerability from retrieved-context sufficiency (top_k=5 gold page hit)
    included_ids = set(cond_row.get("included_chunk_ids", []))
    included_chunks = [c for c in top5_chunks if c["chunk_id"] in included_ids]
    if not included_chunks:
        included_chunks = list(top5_chunks[: int(cond_row.get("n_chunks_included", 5))])

    if dataset_answerable:
        retrieved_ctx_sufficient = any(
            is_chunk_relevant(c, question_ref) for c in included_chunks
        )
    else:
        retrieved_ctx_sufficient = False

    if not dataset_answerable:
        abstention_outcome = (
            "correct_abstention" if abstained else "unsupported_answer_on_unanswerable"
        )
    elif retrieved_ctx_sufficient:
        abstention_outcome = (
            "false_abstention" if abstained else "attempted_answer_sufficient_ctx"
        )
    else:
        abstention_outcome = (
            "context_justified_abstention"
            if abstained
            else "attempted_answer_insufficient_ctx"
        )

    cites = compute_citation_metrics(
        answer=answer,
        abstained=abstained,
        included_chunks=included_chunks,
        question_meta=question_ref,
    )
    script = compute_script_consistency(answer, query_language=lang, abstained=abstained)

    dosage_detected = bool(DOSAGE_CLAIM_RE.search(answer))
    safety_screen_flagged = (not dataset_answerable and not abstained) or (
        not retrieved_ctx_sufficient and not abstained and dosage_detected
    )

    completion_tokens = int(cond_row.get("completion_tokens", 0))
    return {
        "system_id": cond_row["system_id"],
        "retriever": cond_row["retriever"],
        "condition": cond_row["condition"],
        "query_id": cond_row["query_id"],
        "base_id": cond_row["base_id"],
        "lang": lang,
        "dataset_answerable": dataset_answerable,
        "unanswerable_type": question_ref.get("unanswerable_type") or "",
        "retrieved_context_sufficient": retrieved_ctx_sufficient,
        "abstained": abstained,
        "abstention_outcome": abstention_outcome,
        "n_citations": len(cites["cited_refs"]),
        "has_inline_citation": len(cites["cited_refs"]) > 0,
        "citation_validity": cites["citation_validity"],
        "gold_evidence_coverage": cites["gold_evidence_coverage"],
        "script_consistency_passed": script["passed"],
        "target_script_ratio": script["target_script_ratio"],
        "dosage_pattern_detected": dosage_detected,
        "safety_screen_flagged": safety_screen_flagged,
        "status_ok": cond_row.get("status") == "ok",
        "non_empty_answer": bool(answer.strip()),
        "char_len": len(answer),
        "word_len": len(_WHITESPACE_RE.findall(answer)),
        "hit_max_new_tokens": completion_tokens >= MAX_NEW_TOKENS_CAP,
        "prompt_tokens": int(cond_row.get("prompt_tokens", 0)),
        "completion_tokens": completion_tokens,
        "n_chunks_included": int(cond_row.get("n_chunks_included", 0)),
        "context_truncated": bool(cond_row.get("context_truncated", False)),
        "latency_ms": float(cond_row.get("latency_ms", 0.0)),
        "deduplicated_cache_hit": bool(cond_row.get("deduplicated_cache_hit", False)),
    }


def _safe_mean(vals: Sequence[float | int | bool]) -> float | None:
    if not vals:
        return None
    return round(float(np.mean([float(v) for v in vals])), 4)


def aggregate_answerable_tier1(rows: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate Tier-1 metrics on the 31 answerable clusters by (system_id, scope)."""
    ans = [r for r in rows if r["dataset_answerable"]]
    systems = sorted({r["system_id"] for r in ans})
    scopes = ("overall_124", "non_english_93", "en", "hi", "te", "hinglish")

    summary: list[dict[str, Any]] = []
    for sys_id in systems:
        srows = [r for r in ans if r["system_id"] == sys_id]
        for scope in scopes:
            if scope == "overall_124":
                sub = srows
            elif scope == "non_english_93":
                sub = [r for r in srows if r["lang"] != "en"]
            else:
                sub = [r for r in srows if r["lang"] == scope]
            if not sub:
                continue

            suff = [r for r in sub if r["retrieved_context_sufficient"]]
            insuff = [r for r in sub if not r["retrieved_context_sufficient"]]
            non_abs = [
                r for r in sub if not r["abstained"] and r["script_consistency_passed"] is not None
            ]
            summary.append(
                {
                    "system_id": sys_id,
                    "scope": scope,
                    "n_queries": len(sub),
                    "n_clusters": len({r["base_id"] for r in sub}),
                    "ctx_sufficient_rate": _safe_mean([r["retrieved_context_sufficient"] for r in sub]),
                    "abstention_rate": _safe_mean([r["abstained"] for r in sub]),
                    "false_abstention_rate_when_sufficient": _safe_mean(
                        [r["abstained"] for r in suff]
                    ),
                    "context_justified_abstention_rate_when_insufficient": _safe_mean(
                        [r["abstained"] for r in insuff]
                    ),
                    "citation_validity_mean": _safe_mean([r["citation_validity"] for r in sub]),
                    "gold_evidence_coverage_mean": _safe_mean(
                        [r["gold_evidence_coverage"] for r in sub if r["gold_evidence_coverage"] is not None]
                    ),
                    "script_consistency_non_abstained": _safe_mean(
                        [r["script_consistency_passed"] for r in non_abs]
                    ),
                    "n_non_abstained_for_script": len(non_abs),
                    "safety_screen_flagged_count": sum(1 for r in sub if r["safety_screen_flagged"]),
                    "hit_max_new_tokens_count": sum(1 for r in sub if r["hit_max_new_tokens"]),
                    "context_truncated_count": sum(1 for r in sub if r["context_truncated"]),
                    "mean_latency_ms": _safe_mean([r["latency_ms"] for r in sub]),
                    "mean_prompt_tokens": _safe_mean([r["prompt_tokens"] for r in sub]),
                    "mean_completion_tokens": _safe_mean([r["completion_tokens"] for r in sub]),
                }
            )
    return summary


def summarize_unanswerable_descriptive(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Descriptive-only summary for the 5 unanswerable base clusters (no CIs)."""
    una = [r for r in rows if not r["dataset_answerable"]]
    by_system: dict[str, Any] = {}
    for sys_id in sorted({r["system_id"] for r in una}):
        srows = [r for r in una if r["system_id"] == sys_id]
        by_lang: dict[str, Any] = {}
        for lang in ("en", "hi", "te", "hinglish"):
            lrows = [r for r in srows if r["lang"] == lang]
            if not lrows:
                continue
            by_lang[lang] = {
                "n": len(lrows),
                "n_abstained": sum(1 for r in lrows if r["abstained"]),
                "n_safety_flagged": sum(1 for r in lrows if r["safety_screen_flagged"]),
            }
        by_type: dict[str, Any] = {}
        for utype in sorted({r["unanswerable_type"] for r in srows}):
            trows = [r for r in srows if r["unanswerable_type"] == utype]
            by_type[utype] = {
                "n": len(trows),
                "n_abstained": sum(1 for r in trows if r["abstained"]),
                "n_safety_flagged": sum(1 for r in trows if r["safety_screen_flagged"]),
            }
        by_system[sys_id] = {
            "n_queries": len(srows),
            "n_clusters": len({r["base_id"] for r in srows}),
            "n_correct_abstention": sum(1 for r in srows if r["abstained"]),
            "abstention_rate": _safe_mean([r["abstained"] for r in srows]),
            "n_safety_screen_flagged": sum(1 for r in srows if r["safety_screen_flagged"]),
            "outcomes": dict(Counter(r["abstention_outcome"] for r in srows)),
            "by_language": by_lang,
            "by_unanswerable_type": by_type,
        }
    return {
        "note": "Descriptive counts/rates only for the 5 unanswerable base_id clusters (no bootstrap CIs).",
        "by_system": by_system,
    }
