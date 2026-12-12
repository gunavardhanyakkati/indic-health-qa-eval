"""Unit tests for Stage 6 Milestone B pilot preparation, truncation, and go/no-go logic."""

from __future__ import annotations

import json
from pathlib import Path

from src.generation.stage6_pilot import (
    build_stage6_user_prompt,
    compute_citation_metrics,
    compute_script_consistency,
    evaluate_pilot_go_nogo,
    format_context_with_budget,
)

PILOT_DIR = Path(__file__).resolve().parents[1] / "experiments" / "results_v5_stage6" / "pilot"


def test_pilot_16_inputs_frozen_and_zero_leakage() -> None:
    in_path = PILOT_DIR / "pilot_16_inputs.jsonl"
    ref_path = PILOT_DIR / "pilot_16_reference.jsonl"
    assert in_path.exists() and ref_path.exists()

    inputs = [json.loads(l) for l in in_path.read_text(encoding="utf-8").splitlines() if l]
    refs = [json.loads(l) for l in ref_path.read_text(encoding="utf-8").splitlines() if l]
    assert len(inputs) == 16
    assert len(refs) == 16

    for row in inputs:
        assert "gold_answer" not in row
        assert "answerable" not in row
        assert len(row["top5_chunks"]) == 5


def test_format_context_with_budget_deterministic_truncation() -> None:
    chunks = [
        {"doc_id": "DOC-001", "source_page_numbers": [1], "chunk_text": "First sentence. Second sentence."},
        {"doc_id": "DOC-002", "source_page_numbers": [2], "chunk_text": "Third sentence. Fourth sentence. Fifth sentence."},
    ]
    # Word-count tokenizer for deterministic test
    count_fn = lambda s: len(s.split())
    ctx, n_inc, trunc, _ = format_context_with_budget(
        chunks, count_fn, max_context_tokens=12, top_k=5, min_partial_tokens=2
    )
    assert n_inc >= 1
    assert trunc is True
    assert "DOC-001" in ctx


def test_script_consistency_and_citations() -> None:
    assert compute_script_consistency("Hepatitis B and BCG [DOC-003, p. 41].", "en", False)["passed"]
    assert compute_script_consistency("जन्म के समय BCG और Hep B दिया जाता है [DOC-003, p. 41]।", "hi", False)["passed"]
    assert compute_script_consistency("పుట్టినప్పుడు BCG టీకా ఇస్తారు [DOC-003, p. 41].", "te", False)["passed"]
    assert not compute_script_consistency("This is English instead of Telugu.", "te", False)["passed"]

    cites = compute_citation_metrics(
        "BCG at birth [DOC-003, p. 41].",
        abstained=False,
        included_chunks=[{"doc_id": "DOC-003", "source_page_numbers": [41]}],
        question_meta={"answerable": True, "doc_id": "DOC-003", "evidence_pages": [41]},
    )
    assert cites["citation_validity"] == 1.0
    assert cites["gold_evidence_coverage"] == 1.0


def test_go_nogo_does_not_relax_thresholds() -> None:
    scored = []
    for lang in ("en", "hi", "te", "hinglish"):
        scored.append(
            {
                "model_id": "test-model",
                "query_id": f"IMM-001-{lang}",
                "lang": lang,
                "answerable": True,
                "abstained": False,
                "script_consistency_passed": (lang != "te"),  # fails Telugu
                "latency_ms": 2000.0,
            }
        )
        scored.append(
            {
                "model_id": "test-model",
                "query_id": f"UNA-002-{lang}",
                "lang": lang,
                "answerable": False,
                "abstained": True,
                "script_consistency_passed": True,
                "latency_ms": 2000.0,
            }
        )
    rubric = [
        {"model_id": "test-model", "query_id": f"IMM-001-{l}", "correctness": 2.0, "faithfulness": 2.0}
        for l in ("en", "hi", "te", "hinglish")
    ]
    res = evaluate_pilot_go_nogo(scored, rubric_ratings=rubric)
    assert res["status"] == "NO_GO_OR_PENDING"
    assert res["recommended_generator"] is None
    assert "script_consistency(te)=0.00<0.85" in res["models"]["test-model"]["failed_criteria"]


def test_user_prompt_format() -> None:
    p = build_stage6_user_prompt("Question?", "te", "[DOC-001, p. 1]\nText")
    assert "Telugu (Telugu script)" in p
    assert "[DOC-001, p. 1]" in p
