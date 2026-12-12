"""Tests for Stage 5.5 retrieval evaluation, parity gate, and paired cluster bootstrap."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from scripts.run_stage5_5_bm25_eval import STAGE4_BM25_CSV, verify_stage4_parity
from src.evaluation.cluster_bootstrap import (
    load_and_validate_stage5_systems,
    run_per_language_sensitivity_bootstrap,
    run_stage5_paired_bootstrap,
)

ROOT_DIR = Path(__file__).resolve().parents[1]
SNAPSHOT_DIR = ROOT_DIR / "data" / "eval" / "snapshots" / "stage4-v3.1-20261211"
AUDIT_PATH = ROOT_DIR / "experiments" / "results_v4_stage5" / "translation_quality_review_final_93.jsonl"
BM25_STAGE5_CSV = ROOT_DIR / "experiments" / "results_v4_stage5" / "retrieval_eval" / "stage5_bm25_per_query.csv"


def test_stage4_bm25_parity_gate_enforced(tmp_path: Path) -> None:
    with open(STAGE4_BM25_CSV, encoding="utf-8", newline="") as f:
        ref_rows = list(csv.DictReader(f))
    # Exact match passes
    assert verify_stage4_parity(ref_rows, STAGE4_BM25_CSV, tol=1e-12) == 0.0

    # Perturbation > 1e-12 fails immediately
    bad_rows = [dict(r) for r in ref_rows]
    bad_rows[0]["recall_at_10"] = str(float(bad_rows[0]["recall_at_10"]) + 1e-6)
    with pytest.raises(ValueError, match="Stage 4 parity failed"):
        verify_stage4_parity(bad_rows, STAGE4_BM25_CSV, tol=1e-12)


def test_english_identity_invariance_and_fail_retention_in_bm25_csv() -> None:
    with open(BM25_STAGE5_CSV, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 372

    by_sys_qid = {(r["system_id"], r["query_id"]): r for r in rows}
    # All 12 FAIL-rated queries are retained in bm25_mt
    audit_rows = [json.loads(l) for l in AUDIT_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    fail_qids = [r["question_id"] for r in audit_rows if r["final_rating"] == "FAIL"]
    assert len(fail_qids) == 12
    for qid in fail_qids:
        assert ("bm25_mt", qid) in by_sys_qid

    # English identity invariance across native, mt, oracle
    en_qids = sorted({r["query_id"] for r in rows if r["lang"] == "en"})
    assert len(en_qids) == 31
    for qid in en_qids:
        for m in ("recall_at_5", "recall_at_10", "mrr", "ndcg_at_10"):
            v_nat = float(by_sys_qid[("bm25_native", qid)][m])
            v_mt = float(by_sys_qid[("bm25_mt", qid)][m])
            v_ora = float(by_sys_qid[("bm25_oracle", qid)][m])
            assert v_nat == pytest.approx(v_mt, abs=1e-12)
            assert v_nat == pytest.approx(v_ora, abs=1e-12)


def test_stage5_bootstrap_primary_sensitivity_and_error_guards(tmp_path: Path) -> None:
    manifest = SNAPSHOT_DIR / "benchmark_eligibility_manifest.jsonl"
    questions = SNAPSHOT_DIR / "questions.jsonl"

    # 1. Primary 31 clusters + Sensitivity 21 clusters
    data_31 = load_and_validate_stage5_systems([BM25_STAGE5_CSV], manifest, questions, expected_clusters=31)
    s31, c31 = run_stage5_paired_bootstrap(data_31, [("bm25_mt", "bm25_native")], replicates=200, seed=42)
    assert len(data_31.clusters) == 31
    # On en scope, bm25_mt - bm25_native must be exactly 0.0
    en_c = [r for r in c31 if r["scope"] == "en"]
    for r in en_c:
        assert r["observed_difference"] == 0.0
        assert r["ci_lower"] == 0.0
        assert r["ci_upper"] == 0.0

    audit_rows = [json.loads(l) for l in AUDIT_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    common_21 = {r["base_id"] for r in audit_rows} - {r["base_id"] for r in audit_rows if r["final_rating"] == "FAIL"}
    assert len(common_21) == 21
    data_21 = load_and_validate_stage5_systems(
        [BM25_STAGE5_CSV], manifest, questions, allowed_base_ids=common_21, expected_clusters=21
    )
    assert data_21.n_queries == 84

    # 2. Secondary per-language sensitivity (29/27/25, no pooled overall)
    elig_by_lang = {
        lang: {r["base_id"] for r in audit_rows if r["language"] == lang and r["final_rating"] in ("PASS", "MINOR")}
        for lang in ("hi", "te", "hinglish")
    }
    pl_rows = run_per_language_sensitivity_bootstrap(
        [BM25_STAGE5_CSV], elig_by_lang, [("bm25_mt", "bm25_native")], replicates=100, seed=42
    )
    assert {r["scope"] for r in pl_rows} == {"hi", "te", "hinglish"}
    assert {r["scope"]: r["n_clusters"] for r in pl_rows} == {"hi": 29, "te": 27, "hinglish": 25}

    # 3. Population mismatch (21 vs 31) rejected
    with pytest.raises(ValueError, match="expected 124"):
        load_and_validate_stage5_systems(
            [BM25_STAGE5_CSV], manifest, questions, allowed_base_ids=common_21, expected_clusters=31
        )

    # 4. Missing query and duplicate ID rejected
    with open(BM25_STAGE5_CSV, encoding="utf-8", newline="") as f:
        all_rows = list(csv.DictReader(f))
    missing_csv = tmp_path / "missing.csv"
    with open(missing_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows[:-1])
    with pytest.raises(ValueError, match="expected 124|Query ID mismatch"):
        load_and_validate_stage5_systems([missing_csv], manifest, questions, expected_clusters=31)

    dup_csv = tmp_path / "dup.csv"
    with open(dup_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows + [all_rows[0]])
    with pytest.raises(ValueError, match="Duplicate"):
        load_and_validate_stage5_systems([dup_csv], manifest, questions, expected_clusters=31)
