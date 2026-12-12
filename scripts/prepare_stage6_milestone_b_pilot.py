"""Freeze the 16 Stage 6 Milestone B pilot queries and BGE-M3 Native top-5 contexts.

Reads only from frozen Stage 4 snapshot and Milestone A BGE-M3 contexts; writes
exclusively under experiments/results_v5_stage6/pilot/.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.evaluation.snapshot import load_and_validate_snapshot, sha256_file

SNAPSHOT_DIR = ROOT_DIR / "data" / "eval" / "snapshots" / "stage4-v3.1-20261211"
BGE_M3_CONTEXTS_PATH = (
    ROOT_DIR / "experiments" / "results_v5_stage6" / "retrieval_contexts" / "bge_m3_top10_contexts.jsonl"
)
PILOT_DIR = ROOT_DIR / "experiments" / "results_v5_stage6" / "pilot"
PILOT_BASE_IDS: tuple[str, ...] = ("DRTB-001", "IMM-001", "WHOA-001", "UNA-002")
LANGUAGES: tuple[str, ...] = ("en", "hi", "te", "hinglish")


def main() -> int:
    snap = load_and_validate_snapshot(snapshot_dir=SNAPSHOT_DIR)
    if not BGE_M3_CONTEXTS_PATH.exists():
        raise FileNotFoundError(f"Missing Milestone A artifact: {BGE_M3_CONTEXTS_PATH}")

    ctx_by_qid: dict[str, dict[str, Any]] = {}
    with open(BGE_M3_CONTEXTS_PATH, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("system_id") == "bge_m3_native":
                ctx_by_qid[row["query_id"]] = row

    q_by_qid = {q["question_id"]: q for q in snap.all_questions}

    pilot_inputs: list[dict[str, Any]] = []
    pilot_refs: list[dict[str, Any]] = []

    for bid in PILOT_BASE_IDS:
        for lang in LANGUAGES:
            qid = f"{bid}-{lang}"
            q = q_by_qid[qid]
            ctx_row = ctx_by_qid[qid]
            top5 = ctx_row["retrieved_chunks"][:5]
            if len(top5) != 5:
                raise ValueError(f"Expected 5 top chunks for {qid}, got {len(top5)}")

            # Zero gold-answer leakage in pilot_16_inputs.jsonl
            pilot_inputs.append(
                {
                    "snapshot_version": snap.version_id,
                    "query_id": qid,
                    "base_id": bid,
                    "lang": lang,
                    "question": q["question"],
                    "retrieval_system_id": "bge_m3_native",
                    "top5_chunks": top5,
                }
            )
            pilot_refs.append(
                {
                    "query_id": qid,
                    "base_id": bid,
                    "lang": lang,
                    "answerable": bool(q.get("answerable", False)),
                    "unanswerable_type": q.get("unanswerable_type"),
                    "doc_id": q.get("doc_id"),
                    "evidence_pages": list(q.get("evidence_pages", [])),
                    "gold_answer": q.get("gold_answer", ""),
                }
            )

    PILOT_DIR.mkdir(parents=True, exist_ok=True)
    in_path = PILOT_DIR / "pilot_16_inputs.jsonl"
    ref_path = PILOT_DIR / "pilot_16_reference.jsonl"

    with open(in_path, "w", encoding="utf-8") as f:
        for row in pilot_inputs:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    with open(ref_path, "w", encoding="utf-8") as f:
        for row in pilot_refs:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "snapshot_version": snap.version_id,
        "pilot_base_ids": list(PILOT_BASE_IDS),
        "languages": list(LANGUAGES),
        "n_pilot_queries": len(pilot_inputs),
        "retrieval_source": "bge_m3_native_top5",
        "checksums_sha256": {
            "bge_m3_top10_contexts.jsonl": sha256_file(BGE_M3_CONTEXTS_PATH),
            "pilot_16_inputs.jsonl": sha256_file(in_path),
            "pilot_16_reference.jsonl": sha256_file(ref_path),
        },
    }
    (PILOT_DIR / "pilot_inputs_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Froze {len(pilot_inputs)} pilot inputs to {in_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
