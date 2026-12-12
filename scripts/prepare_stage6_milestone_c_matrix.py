"""Stage 6 Milestone C: Build the 684-row condition matrix & 612-key deduplicated inputs.

Uses frozen Milestone A contexts (bm25_top10_contexts.jsonl and bge_m3_top10_contexts.jsonl)
and the frozen Gemma-2-9B-IT revision from Milestone B, preserving pilot limitations.
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.evaluation.snapshot import sha256_file
from src.generation.stage6_pilot import MAX_CONTEXT_TOKENS, MAX_NEW_TOKENS, STAGE6_SYSTEM_PROMPT

CTX_DIR = ROOT_DIR / "experiments" / "results_v5_stage6" / "retrieval_contexts"
PILOT_DIR = ROOT_DIR / "experiments" / "results_v5_stage6" / "pilot"
GEN_DIR = ROOT_DIR / "experiments" / "results_v5_stage6" / "generations"

MODEL_ID = "google/gemma-2-9b-it"
MODEL_REVISION = "11c9b309abf73637e4b6f9a3fa1e92e615547819"
QUANTIZATION = "bnb_4bit_nf4_double_fp16"
DECODING_PARAMS = {
    "do_sample": False,
    "temperature": 0.0,
    "top_p": 1.0,
    "max_new_tokens": MAX_NEW_TOKENS,
    "seed": 42,
}
ALLOWED_SYSTEMS: tuple[str, ...] = (
    "bm25_native",
    "bge_m3_native",
    "bm25_mt",
    "bge_m3_mt",
    "bge_m3_oracle",
)


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def compute_generation_cache_key(
    retriever: str,
    top5_chunk_ids: list[str],
    original_question: str,
    lang: str,
    prompt_sha256: str,
) -> str:
    payload = {
        "retriever": retriever,
        "top5_chunk_ids": top5_chunk_ids,
        "original_question": original_question,
        "lang": lang,
        "model_id": MODEL_ID,
        "model_revision": MODEL_REVISION,
        "quantization": QUANTIZATION,
        "max_context_tokens": MAX_CONTEXT_TOKENS,
        "prompt_sha256": prompt_sha256,
        "decoding": DECODING_PARAMS,
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def main() -> int:
    bm25_path = CTX_DIR / "bm25_top10_contexts.jsonl"
    bge_path = CTX_DIR / "bge_m3_top10_contexts.jsonl"
    pilot_meta_path = PILOT_DIR / "pilot_meta_gemma_2_9b_it_4bit.json"
    pilot_decision_path = PILOT_DIR / "pilot_final_selection_decision.json"

    for p in (bm25_path, bge_path, pilot_meta_path, pilot_decision_path):
        if not p.exists():
            raise FileNotFoundError(f"Required input missing: {p}")

    pilot_meta = json.loads(pilot_meta_path.read_text(encoding="utf-8"))
    if pilot_meta.get("model_revision") != MODEL_REVISION:
        raise ValueError(
            f"Gemma revision mismatch: expected {MODEL_REVISION}, got {pilot_meta.get('model_revision')}"
        )

    pilot_decision = json.loads(pilot_decision_path.read_text(encoding="utf-8"))
    gemma_gate = pilot_decision["go_nogo_decision"]["models"][MODEL_ID]

    prompt_sha256 = hashlib.sha256(STAGE6_SYSTEM_PROMPT.encode("utf-8")).hexdigest()

    all_ctx = _load_jsonl(bm25_path) + _load_jsonl(bge_path)
    selected = [r for r in all_ctx if r["system_id"] in ALLOWED_SYSTEMS]
    if len(selected) != 684:
        raise ValueError(f"Expected 684 condition rows, got {len(selected)}")

    condition_rows: list[dict[str, Any]] = []
    unique_calls: dict[str, dict[str, Any]] = {}

    for row in selected:
        top5 = row["retrieved_chunks"][:5]
        if len(top5) != 5:
            raise ValueError(f"Expected 5 chunks for ({row['system_id']}, {row['query_id']})")
        top5_ids = [c["chunk_id"] for c in top5]
        cache_key = compute_generation_cache_key(
            retriever=row["retriever"],
            top5_chunk_ids=top5_ids,
            original_question=row["original_question"],
            lang=row["lang"],
            prompt_sha256=prompt_sha256,
        )
        is_dedup_hit = cache_key in unique_calls

        condition_rows.append(
            {
                "snapshot_version": row["snapshot_version"],
                "system_id": row["system_id"],
                "retriever": row["retriever"],
                "condition": row["condition"],
                "query_id": row["query_id"],
                "base_id": row["base_id"],
                "lang": row["lang"],
                "generation_cache_key": cache_key,
                "deduplicated_cache_hit": is_dedup_hit,
                "top5_chunk_ids": top5_ids,
            }
        )

        if not is_dedup_hit:
            # Zero gold_answer or answerable leakage in generation input
            unique_calls[cache_key] = {
                "generation_cache_key": cache_key,
                "snapshot_version": row["snapshot_version"],
                "retriever": row["retriever"],
                "query_id": row["query_id"],
                "base_id": row["base_id"],
                "lang": row["lang"],
                "question": row["original_question"],
                "top5_chunks": top5,
            }

    n_unique = len(unique_calls)
    n_hits = sum(1 for r in condition_rows if r["deduplicated_cache_hit"])
    n_en_hits = sum(
        1 for r in condition_rows if r["deduplicated_cache_hit"] and r["lang"] == "en"
    )
    if n_en_hits != 72 or n_unique + n_hits != 684:
        raise ValueError(
            f"Unexpected deduplication counts: unique={n_unique}, hits={n_hits}, en_hits={n_en_hits}"
        )

    GEN_DIR.mkdir(parents=True, exist_ok=True)
    cond_path = GEN_DIR / "stage6_condition_matrix.jsonl"
    uniq_path = GEN_DIR / "stage6_unique_call_inputs.jsonl"

    with open(cond_path, "w", encoding="utf-8") as f:
        for r in condition_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(uniq_path, "w", encoding="utf-8") as f:
        for r in unique_calls.values():
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "snapshot_version": "stage4-v3.1-20261211",
        "generator": {
            "model_id": MODEL_ID,
            "model_revision": MODEL_REVISION,
            "license": "gemma",
            "quantization": QUANTIZATION,
            "decoding": DECODING_PARAMS,
            "max_context_tokens": MAX_CONTEXT_TOKENS,
            "prompt_sha256": prompt_sha256,
            "selection_status": "BEST_AVAILABLE_PILOT_DID_NOT_PASS_GATE",
            "pilot_go_nogo_passed": gemma_gate["go_nogo_passed"],
            "pilot_failed_criteria": gemma_gate["failed_criteria"],
            "limitation_note": (
                "google/gemma-2-9b-it is used as the best-available open-weight generator "
                "from Milestone B despite failing the 0.85 script-consistency gate in "
                "Hindi (0.6667) and Telugu (0.6667)."
            ),
        },
        "counts": {
            "condition_rows": len(condition_rows),
            "unique_generation_calls": n_unique,
            "deduplicated_cache_hits": n_hits,
            "en_identity_cache_hits": n_en_hits,
            "non_en_identical_top5_cache_hits": n_hits - n_en_hits,
            "by_system": dict(Counter(r["system_id"] for r in condition_rows)),
        },
        "checksums_sha256": {
            "bm25_top10_contexts.jsonl": sha256_file(bm25_path),
            "bge_m3_top10_contexts.jsonl": sha256_file(bge_path),
            "stage6_condition_matrix.jsonl": sha256_file(cond_path),
            "stage6_unique_call_inputs.jsonl": sha256_file(uniq_path),
        },
    }
    (GEN_DIR / "stage6_matrix_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Prepared {len(condition_rows)} condition rows -> {n_unique} unique calls ({n_hits} dedup hits).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
