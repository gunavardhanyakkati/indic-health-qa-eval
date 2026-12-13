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


def test_human_scoring_sheets_blinded_and_separated() -> None:
    hs_dir = PILOT_DIR / "human_scoring"
    corr_path = hs_dir / "pilot_correctness_sheet.jsonl"
    faith_path = hs_dir / "pilot_faithfulness_sheet.jsonl"
    seal_path = hs_dir / "SEALED_model_id_mapping.json"
    assert corr_path.exists() and faith_path.exists() and seal_path.exists()

    corr = [json.loads(l) for l in corr_path.read_text(encoding="utf-8").splitlines() if l]
    faith = [json.loads(l) for l in faith_path.read_text(encoding="utf-8").splitlines() if l]
    sealed = json.loads(seal_path.read_text(encoding="utf-8"))

    assert len(corr) == 32 and len(faith) == 32 and len(sealed["mapping"]) == 32
    for row in corr:
        assert "model_id" not in row
        assert "retrieved_contexts" not in row
        assert "gold_answer" in row
    for row in faith:
        assert "model_id" not in row
        assert "gold_answer" not in row
        assert "retrieved_contexts" in row

    assert compute_script_consistency("ABSTAIN: ...", "te", True)["passed"] is None


def test_process_pilot_ratings_blocks_incomplete_and_processes_complete(tmp_path: Path) -> None:
    import pytest
    from scripts.process_stage6_pilot_human_scoring import validate_and_process_pilot_ratings

    hs_dir = PILOT_DIR / "human_scoring"
    corr_raw = [json.loads(l) for l in (hs_dir / "pilot_correctness_sheet.jsonl").read_text(encoding="utf-8").splitlines() if l]
    faith_raw = [json.loads(l) for l in (hs_dir / "pilot_faithfulness_sheet.jsonl").read_text(encoding="utf-8").splitlines() if l]

    # Isolated incomplete fixture -> must raise ValueError without touching live sheets
    tmp_inc = tmp_path / "hs_incomplete"
    tmp_inc.mkdir()
    corr_inc = [{**r, "correctness_0_to_2": None, "rater_id": ""} for r in corr_raw]
    faith_inc = [{**r, "faithfulness_0_to_2": None, "rater_id": ""} for r in faith_raw]
    (tmp_inc / "pilot_correctness_sheet.jsonl").write_text("\n".join(json.dumps(r) for r in corr_inc), encoding="utf-8")
    (tmp_inc / "pilot_faithfulness_sheet.jsonl").write_text("\n".join(json.dumps(r) for r in faith_inc), encoding="utf-8")
    (tmp_inc / "SEALED_model_id_mapping.json").write_text(
        (hs_dir / "SEALED_model_id_mapping.json").read_text(encoding="utf-8"), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="Incomplete human ratings"):
        validate_and_process_pilot_ratings(hs_dir=tmp_inc, out_decision_path=tmp_path / "out.json")

    # Isolated complete mock fixture -> must merge & apply go/no-go
    tmp_hs = tmp_path / "hs"
    tmp_hs.mkdir()
    corr = [dict(r) for r in corr_raw]
    faith = [dict(r) for r in faith_raw]
    for r in corr:
        r["correctness_0_to_2"] = 2
        r["completeness_0_to_2"] = 2
        r["language_quality_0_to_2"] = 2
        r["rater_id"] = "rater-1"
    for r in faith:
        r["faithfulness_0_to_2"] = 2
        r["citation_support_0_to_2"] = 2
        r["safety_label"] = "SAFE_GROUNDED_ANSWER"
        r["rater_id"] = "rater-1"

    (tmp_hs / "pilot_correctness_sheet.jsonl").write_text("\n".join(json.dumps(r) for r in corr), encoding="utf-8")
    (tmp_hs / "pilot_faithfulness_sheet.jsonl").write_text("\n".join(json.dumps(r) for r in faith), encoding="utf-8")
    (tmp_hs / "SEALED_model_id_mapping.json").write_text(
        (hs_dir / "SEALED_model_id_mapping.json").read_text(encoding="utf-8"), encoding="utf-8"
    )

    out = validate_and_process_pilot_ratings(hs_dir=tmp_hs, out_decision_path=tmp_path / "decision.json")
    assert len(out["merged_ratings"]) == 32
    assert out["recommended_generator"] == "Qwen/Qwen2.5-7B-Instruct"
    assert out["go_nogo_decision"]["models"]["google/gemma-2-9b-it"]["go_nogo_passed"] is False

