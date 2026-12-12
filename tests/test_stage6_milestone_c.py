"""Unit tests for Stage 6 Milestone C matrix, deduplication, and zero-leakage invariants."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

GEN_DIR = Path(__file__).resolve().parents[1] / "experiments" / "results_v5_stage6" / "generations"


def test_milestone_c_matrix_684_and_612_unique() -> None:
    cond_path = GEN_DIR / "stage6_condition_matrix.jsonl"
    uniq_path = GEN_DIR / "stage6_unique_call_inputs.jsonl"
    man_path = GEN_DIR / "stage6_matrix_manifest.json"
    assert cond_path.exists() and uniq_path.exists() and man_path.exists()

    conds = [json.loads(l) for l in cond_path.read_text(encoding="utf-8").splitlines() if l]
    uniqs = [json.loads(l) for l in uniq_path.read_text(encoding="utf-8").splitlines() if l]
    manifest = json.loads(man_path.read_text(encoding="utf-8"))

    assert len(conds) == 684
    assert len(uniqs) == 587
    assert sum(1 for c in conds if c["deduplicated_cache_hit"]) == 97
    assert sum(1 for c in conds if c["deduplicated_cache_hit"] and c["lang"] == "en") == 72

    by_sys = Counter(c["system_id"] for c in conds)
    assert by_sys == {
        "bm25_native": 144,
        "bge_m3_native": 144,
        "bm25_mt": 144,
        "bge_m3_mt": 144,
        "bge_m3_oracle": 108,
    }

    uniq_keys = {u["generation_cache_key"] for u in uniqs}
    assert len(uniq_keys) == 587
    assert all(c["generation_cache_key"] in uniq_keys for c in conds)

    # Verify zero leakage in unique call inputs
    for u in uniqs:
        assert "gold_answer" not in u
        assert "answerable" not in u
        assert "evidence_pages" not in u
        assert len(u["top5_chunks"]) == 5

    # Verify frozen Gemma revision and preserved pilot limitation
    gen_meta = manifest["generator"]
    assert gen_meta["model_id"] == "google/gemma-2-9b-it"
    assert gen_meta["model_revision"] == "11c9b309abf73637e4b6f9a3fa1e92e615547819"
    assert gen_meta["pilot_go_nogo_passed"] is False
    assert "script_consistency(hi)=0.67<0.85" in gen_meta["pilot_failed_criteria"]
    assert "script_consistency(te)=0.67<0.85" in gen_meta["pilot_failed_criteria"]
