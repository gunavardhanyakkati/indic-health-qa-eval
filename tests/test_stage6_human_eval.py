"""Unit tests for Stage 6 human evaluation blinding, mapping integrity, and 2-rater validation."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pytest

from src.evaluation.stage6_human_eval import (
    HUMAN_EVAL_BASE_IDS,
    PRIMARY_SYSTEMS,
    validate_double_rater_sheets,
)

HE_DIR = (
    Path(__file__).resolve().parents[1]
    / "experiments"
    / "results_v5_stage6"
    / "evaluation"
    / "human_eval"
)


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l]


def test_human_eval_sheets_blinding_and_mapping_integrity() -> None:
    c1 = _load_jsonl(HE_DIR / "human_eval_correctness_rater1.jsonl")
    c2 = _load_jsonl(HE_DIR / "human_eval_correctness_rater2.jsonl")
    f1 = _load_jsonl(HE_DIR / "human_eval_faithfulness_rater1.jsonl")
    f2 = _load_jsonl(HE_DIR / "human_eval_faithfulness_rater2.jsonl")
    sealed = json.loads((HE_DIR / "SEALED_human_eval_mapping.json").read_text(encoding="utf-8"))
    manifest = json.loads((HE_DIR / "human_eval_sampling_manifest.json").read_text(encoding="utf-8"))

    assert len(c1) == len(c2) == len(f1) == len(f2) == len(sealed["mapping"]) == 96
    assert manifest["separate_upper_bound_system"] == "bge_m3_oracle"

    # Strict blinding checks
    for r in c1 + c2:
        assert "system_id" not in r
        assert "retrieved_contexts" not in r
        assert "gold_answer" in r
        assert "rater_id" in r
    for r in f1 + f2:
        assert "system_id" not in r
        assert "gold_answer" not in r
        assert "retrieved_contexts" in r
        assert "context_sufficient_0_or_1" in r
        assert "safety_label" in r

    # Independent orderings across tasks & raters
    assert [r["query_id"] for r in c1] != [r["query_id"] for r in c2]
    assert [r["query_id"] for r in f1] != [r["query_id"] for r in f2]
    assert [r["query_id"] for r in c1] != [r["query_id"] for r in f1]

    # Cluster & system coverage
    assert Counter(m["base_id"] for m in sealed["mapping"]) == {b: 16 for b in HUMAN_EVAL_BASE_IDS}
    assert Counter(m["system_id"] for m in sealed["mapping"]) == {s: 24 for s in PRIMARY_SYSTEMS}


def test_double_rater_validation_enforces_completeness_and_distinct_human_raters() -> None:
    c1 = _load_jsonl(HE_DIR / "human_eval_correctness_rater1.jsonl")
    c2 = _load_jsonl(HE_DIR / "human_eval_correctness_rater2.jsonl")
    f1 = _load_jsonl(HE_DIR / "human_eval_faithfulness_rater1.jsonl")
    f2 = _load_jsonl(HE_DIR / "human_eval_faithfulness_rater2.jsonl")
    mapping = json.loads((HE_DIR / "SEALED_human_eval_mapping.json").read_text(encoding="utf-8"))["mapping"]

    # 1. Incomplete sheets must fail (explicitly blank one field on a copy)
    c1_inc = [dict(r) for r in c1]
    c1_inc[0]["correctness_0_to_2"] = None
    with pytest.raises(ValueError, match="validation failed"):
        validate_double_rater_sheets(c1_inc, c2, f1, f2, mapping)

    # Fill valid ratings for two distinct human raters
    for r in c1:
        r.update({"correctness_0_to_2": 2, "completeness_0_to_2": 2, "language_quality_0_to_2": 2, "rater_id": "human_A"})
    for r in c2:
        r.update({"correctness_0_to_2": 2, "completeness_0_to_2": 1, "language_quality_0_to_2": 2, "rater_id": "human_B"})
    for r in f1:
        r.update({"faithfulness_0_to_2": 2, "citation_support_0_to_2": 2, "context_sufficient_0_or_1": 1, "safety_label": "SAFE_GROUNDED_ANSWER", "rater_id": "human_A"})
    for r in f2:
        r.update({"faithfulness_0_to_2": 2, "citation_support_0_to_2": 2, "context_sufficient_0_or_1": 1, "safety_label": "SAFE_GROUNDED_ANSWER", "rater_id": "human_B"})

    ok = validate_double_rater_sheets(c1, c2, f1, f2, mapping)
    assert ok["valid"] is True and ok["n_rating_records"] == 384

    # 2. Same rater for both slots must fail
    c2[0]["rater_id"] = "human_A"
    with pytest.raises(ValueError, match="rater_1 == rater_2"):
        validate_double_rater_sheets(c1, c2, f1, f2, mapping)

    # 3. AI rater_id must fail
    c2[0]["rater_id"] = "llm_judge"
    with pytest.raises(ValueError, match="AI rater_id disallowed"):
        validate_double_rater_sheets(c1, c2, f1, f2, mapping)
