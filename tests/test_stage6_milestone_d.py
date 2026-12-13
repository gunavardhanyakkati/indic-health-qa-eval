"""Unit tests for Stage 6 Milestone D Tier-1 automated evaluation."""

from __future__ import annotations

import json
from pathlib import Path

from src.evaluation.stage6_tier1 import (
    score_tier1_condition_row,
    summarize_unanswerable_descriptive,
)

EVAL_DIR = Path(__file__).resolve().parents[1] / "experiments" / "results_v5_stage6" / "evaluation"


def test_tier1_separates_answerability_from_context_sufficiency() -> None:
    q_ref = {
        "question_id": "IMM-001-en",
        "base_id": "IMM-001",
        "doc_id": "DOC-003",
        "evidence_pages": [41],
        "answerable": True,
    }
    miss_chunks = [{"chunk_id": "C1", "doc_id": "DOC-001", "source_page_numbers": [1], "chunk_text": "TB"}]
    hit_chunks = [{"chunk_id": "C2", "doc_id": "DOC-003", "source_page_numbers": [41], "chunk_text": "BCG"}]

    row_base = {
        "system_id": "bm25_native",
        "retriever": "bm25",
        "condition": "native",
        "query_id": "IMM-001-en",
        "base_id": "IMM-001",
        "lang": "en",
        "included_chunk_ids": ["C1"],
        "completion_tokens": 20,
        "prompt_tokens": 100,
        "status": "ok",
        "answer": "ABSTAIN: Insufficient evidence in retrieved passages.",
    }
    res_miss = score_tier1_condition_row(row_base, q_ref, miss_chunks)
    assert res_miss["dataset_answerable"] is True
    assert res_miss["retrieved_context_sufficient"] is False
    assert res_miss["abstention_outcome"] == "context_justified_abstention"
    assert res_miss["script_consistency_passed"] is None

    row_hit = {**row_base, "included_chunk_ids": ["C2"]}
    res_hit = score_tier1_condition_row(row_hit, q_ref, hit_chunks)
    assert res_hit["retrieved_context_sufficient"] is True
    assert res_hit["abstention_outcome"] == "false_abstention"


def test_tier1_outputs_684_rows_and_preserves_gemma_limitation() -> None:
    per_row_path = EVAL_DIR / "tier1_per_row_results.jsonl"
    man_path = EVAL_DIR / "stage6_tier1_eval_manifest.json"
    una_path = EVAL_DIR / "tier1_unanswerable_descriptive_summary.json"
    assert per_row_path.exists() and man_path.exists() and una_path.exists()

    rows = [json.loads(l) for l in per_row_path.read_text(encoding="utf-8").splitlines() if l]
    assert len(rows) == 684
    assert sum(1 for r in rows if r["dataset_answerable"]) == 589
    assert sum(1 for r in rows if not r["dataset_answerable"]) == 95

    manifest = json.loads(man_path.read_text(encoding="utf-8"))
    assert manifest["generator"]["pilot_go_nogo_passed"] is False
    assert "script_consistency(hi)=0.67<0.85" in manifest["generator"]["pilot_failed_criteria"]
    assert manifest["milestone_c_provenance_reconciliation"]["stage6_condition_matrix.jsonl"]["lf_normalized_identical"] is True

    una = summarize_unanswerable_descriptive(rows)
    assert "no bootstrap CIs" in una["note"]
