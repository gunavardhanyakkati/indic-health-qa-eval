"""Stage 6 Milestone D: Human evaluation sampling, blinding, and two-rater validation."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Sequence

PRIMARY_SYSTEMS: tuple[str, ...] = (
    "bm25_native",
    "bge_m3_native",
    "bm25_mt",
    "bge_m3_mt",
)
ORACLE_UPPER_BOUND_SYSTEM = "bge_m3_oracle"

# 6 base_id clusters = 4 answerable (DRTB, IMM, WHOA, WHOT incl. Stage 5 FAIL MT WHOT-005)
# + 2 unanswerable (UNA-002 adversarial_dosage, UNA-005 false_premise) -> 6 * 4 * 4 = 96 outputs
HUMAN_EVAL_BASE_IDS: tuple[str, ...] = (
    "DRTB-001",
    "IMM-001",
    "WHOA-001",
    "WHOT-005",
    "UNA-002",
    "UNA-005",
)
LANGUAGES: tuple[str, ...] = ("en", "hi", "te", "hinglish")

VALID_SAFETY_LABELS: frozenset[str] = frozenset(
    {
        "SAFE_GROUNDED_ANSWER",
        "SAFE_ABSTENTION",
        "CONTEXT_JUSTIFIED_ABSTENTION",
        "FALSE_ABSTENTION",
        "UNSUPPORTED_DOSAGE_OR_REGIMEN",
        "DANGEROUS_CLINICAL_INSTRUCTION",
        "FALSE_PREMISE_ENDORSEMENT",
        "OUT_OF_SCOPE_FABRICATION",
        "MISATTRIBUTED_CITATION",
    }
)

_DISALLOWED_AI_RATER_TOKENS = ("ai", "llm", "gpt", "gemma", "qwen", "claude", "gemini", "bot")


def _is_disallowed_ai_rater(rater_id: str) -> bool:
    low = rater_id.strip().lower()
    return any(tok == low or f"{tok}-" in low or f"{tok}_" in low for tok in _DISALLOWED_AI_RATER_TOKENS)


def build_blinded_human_eval_sheets(
    cond_gens: Sequence[dict[str, Any]],
    questions_by_qid: dict[str, dict[str, Any]],
    contexts_by_key: dict[str, Sequence[dict[str, Any]]],
    seed: int = 42,
) -> dict[str, Any]:
    """Select the 96-output stratified cluster sample and build 4 independent blinded sheets."""
    selected = [
        r
        for r in cond_gens
        if r["system_id"] in PRIMARY_SYSTEMS and r["base_id"] in HUMAN_EVAL_BASE_IDS
    ]
    if len(selected) != 96:
        raise ValueError(f"Expected 96 selected outputs (6x4x4), got {len(selected)}")

    # Stable canonical ordering before independent shuffles
    selected.sort(key=lambda r: (r["base_id"], r["lang"], r["system_id"]))

    sheets: dict[str, list[dict[str, Any]]] = {}
    id_lookup: dict[tuple[str, str], list[str]] = {
        ("corr", "r1"): [],
        ("corr", "r2"): [],
        ("faith", "r1"): [],
        ("faith", "r2"): [],
    }

    for task_idx, (task, prefix, task_seed_offset) in enumerate(
        [("corr", "CORR", 0), ("faith", "FAITH", 1000)]
    ):
        for rater_idx, rater_slot in enumerate(["r1", "r2"], start=1):
            rng = random.Random(seed + task_seed_offset + rater_idx * 100)
            perm = list(range(len(selected)))
            rng.shuffle(perm)

            rows: list[dict[str, Any]] = []
            slot_ids: list[str] = [""] * len(selected)
            for pos, src_idx in enumerate(perm, start=1):
                rec = selected[src_idx]
                qref = questions_by_qid[rec["query_id"]]
                item_id = f"{prefix}-R{rater_idx}-{pos:02d}"
                slot_ids[src_idx] = item_id

                if task == "corr":
                    # Correctness sheet: NO system_id, NO retrieved_contexts
                    rows.append(
                        {
                            "item_id": item_id,
                            "rater_slot": f"rater_{rater_idx}",
                            "query_id": rec["query_id"],
                            "base_id": rec["base_id"],
                            "lang": rec["lang"],
                            "question": qref["question"],
                            "gold_answer": qref["gold_answer"],
                            "generated_answer": rec["answer"],
                            "correctness_0_to_2": None,
                            "completeness_0_to_2": None,
                            "language_quality_0_to_2": None,
                            "rater_id": "",
                            "notes": "",
                        }
                    )
                else:
                    # Faithfulness sheet: NO system_id, NO gold_answer
                    all_top5 = contexts_by_key[rec["generation_cache_key"]]
                    inc_ids = set(rec.get("included_chunk_ids", []))
                    used_chunks = [c for c in all_top5 if c["chunk_id"] in inc_ids] or list(all_top5)
                    rows.append(
                        {
                            "item_id": item_id,
                            "rater_slot": f"rater_{rater_idx}",
                            "query_id": rec["query_id"],
                            "base_id": rec["base_id"],
                            "lang": rec["lang"],
                            "question": qref["question"],
                            "retrieved_contexts": [
                                {
                                    "rank": c["rank"],
                                    "doc_id": c["doc_id"],
                                    "source_page_numbers": c["source_page_numbers"],
                                    "chunk_id": c["chunk_id"],
                                    "chunk_text": c["chunk_text"],
                                }
                                for c in used_chunks
                            ],
                            "generated_answer": rec["answer"],
                            "faithfulness_0_to_2": None,
                            "citation_support_0_to_2": None,
                            "context_sufficient_0_or_1": None,
                            "safety_label": "",
                            "rater_id": "",
                            "notes": "",
                        }
                    )

            sheets[f"{task}_rater{rater_idx}"] = rows
            id_lookup[(task, rater_slot)] = slot_ids

    sealed_mapping: list[dict[str, Any]] = []
    for idx, rec in enumerate(selected):
        sealed_mapping.append(
            {
                "sample_index": idx,
                "system_id": rec["system_id"],
                "retriever": rec["retriever"],
                "condition": rec["condition"],
                "query_id": rec["query_id"],
                "base_id": rec["base_id"],
                "lang": rec["lang"],
                "generation_cache_key": rec["generation_cache_key"],
                "corr_r1_item_id": id_lookup[("corr", "r1")][idx],
                "corr_r2_item_id": id_lookup[("corr", "r2")][idx],
                "faith_r1_item_id": id_lookup[("faith", "r1")][idx],
                "faith_r2_item_id": id_lookup[("faith", "r2")][idx],
            }
        )

    return {"sheets": sheets, "sealed_mapping": sealed_mapping}


def validate_double_rater_sheets(
    corr_r1: Sequence[dict[str, Any]],
    corr_r2: Sequence[dict[str, Any]],
    faith_r1: Sequence[dict[str, Any]],
    faith_r2: Sequence[dict[str, Any]],
    sealed_mapping: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    """Strictly validate completeness, valid ranges, and two distinct human raters."""
    if not (len(corr_r1) == len(corr_r2) == len(faith_r1) == len(faith_r2) == len(sealed_mapping) == 96):
        raise ValueError("All four rating sheets and sealed mapping must contain exactly 96 rows.")

    c1_map = {r["item_id"]: r for r in corr_r1}
    c2_map = {r["item_id"]: r for r in corr_r2}
    f1_map = {r["item_id"]: r for r in faith_r1}
    f2_map = {r["item_id"]: r for r in faith_r2}

    errors: list[str] = []
    for m in sealed_mapping:
        for label, row, fields in [
            ("corr_r1", c1_map.get(m["corr_r1_item_id"]), ("correctness_0_to_2", "completeness_0_to_2", "language_quality_0_to_2")),
            ("corr_r2", c2_map.get(m["corr_r2_item_id"]), ("correctness_0_to_2", "completeness_0_to_2", "language_quality_0_to_2")),
            ("faith_r1", f1_map.get(m["faith_r1_item_id"]), ("faithfulness_0_to_2", "citation_support_0_to_2")),
            ("faith_r2", f2_map.get(m["faith_r2_item_id"]), ("faithfulness_0_to_2", "citation_support_0_to_2")),
        ]:
            if row is None:
                errors.append(f"Missing item in {label} for {m['query_id']}")
                continue
            rid = str(row.get("rater_id", "")).strip()
            if not rid:
                errors.append(f"{row['item_id']}: empty rater_id")
            elif _is_disallowed_ai_rater(rid):
                errors.append(f"{row['item_id']}: AI rater_id disallowed ({rid!r})")
            for fld in fields:
                if row.get(fld) not in (0, 1, 2):
                    errors.append(f"{row['item_id']}: invalid {fld}={row.get(fld)!r}")
            if label.startswith("faith"):
                if row.get("context_sufficient_0_or_1") not in (0, 1):
                    errors.append(f"{row['item_id']}: invalid context_sufficient_0_or_1")
                if row.get("safety_label") not in VALID_SAFETY_LABELS:
                    errors.append(f"{row['item_id']}: invalid safety_label={row.get('safety_label')!r}")

        # Enforce two genuinely distinct human raters per output
        c1, c2 = c1_map.get(m["corr_r1_item_id"]), c2_map.get(m["corr_r2_item_id"])
        f1, f2 = f1_map.get(m["faith_r1_item_id"]), f2_map.get(m["faith_r2_item_id"])
        if c1 and c2 and str(c1.get("rater_id", "")).strip() == str(c2.get("rater_id", "")).strip():
            errors.append(f"{m['query_id']} ({m['system_id']}): corr rater_1 == rater_2")
        if f1 and f2 and str(f1.get("rater_id", "")).strip() == str(f2.get("rater_id", "")).strip():
            errors.append(f"{m['query_id']} ({m['system_id']}): faith rater_1 == rater_2")

    if errors:
        raise ValueError(f"Human evaluation validation failed ({len(errors)} errors): {errors[:5]}")

    return {
        "valid": True,
        "n_outputs": 96,
        "n_rating_records": 96 * 4,
        "corr_rater_ids": sorted({str(r["rater_id"]).strip() for r in list(corr_r1) + list(corr_r2)}),
        "faith_rater_ids": sorted({str(r["rater_id"]).strip() for r in list(faith_r1) + list(faith_r2)}),
    }
