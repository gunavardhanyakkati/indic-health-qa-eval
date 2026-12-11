"""Tests for Stage 4.5 paired cluster bootstrap validation."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import pytest

from src.evaluation.cluster_bootstrap import (
    LANGUAGES,
    load_and_validate_paired_results,
    run_paired_cluster_bootstrap,
)


def _write_synthetic_inputs(
    tmp_path: Path,
    n_clusters: int = 3,
    drop_neural_row: bool = False,
    duplicate_neural_row: bool = False,
    drop_lang_variant: bool = False,
) -> tuple[Path, Path, Path, Path]:
    bm25_path = tmp_path / "bm25.csv"
    neural_path = tmp_path / "neural.csv"
    manifest_path = tmp_path / "manifest.jsonl"
    questions_path = tmp_path / "questions.jsonl"

    bm25_rows = []
    neural_rows = []
    manifest_rows = []
    question_rows = []

    for c_idx in range(n_clusters):
        base_id = f"BASE-{c_idx:03d}"
        for l_idx, lang in enumerate(LANGUAGES):
            if drop_lang_variant and c_idx == 0 and lang == "te":
                continue
            qid = f"{base_id}-{lang}"
            bm25_val = 0.2 * (c_idx + 1)
            neural_val = bm25_val + 0.15
            bm25_rows.append(
                {
                    "query_id": qid,
                    "base_id": base_id,
                    "lang": lang,
                    "recall_at_5": bm25_val,
                    "recall_at_10": bm25_val,
                    "mrr": bm25_val,
                    "ndcg_at_10": bm25_val,
                }
            )
            if not (drop_neural_row and c_idx == 0 and lang == "hi"):
                neural_rows.append(
                    {
                        "query_id": qid,
                        "base_id": base_id,
                        "lang": lang,
                        "model_id": "model-a",
                        "recall_at_5": neural_val,
                        "recall_at_10": neural_val,
                        "mrr": neural_val,
                        "ndcg_at_10": neural_val,
                    }
                )
            if duplicate_neural_row and c_idx == 0 and lang == "en":
                neural_rows.append(dict(neural_rows[-1]))

            manifest_rows.append(
                {"question_id": qid, "eligibility_group": "primary_eval"}
            )
            question_rows.append(
                {"question_id": qid, "base_id": base_id, "answerable": True}
            )

    with open(bm25_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(bm25_rows[0].keys()))
        w.writeheader()
        w.writerows(bm25_rows)

    with open(neural_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(neural_rows[0].keys()))
        w.writeheader()
        w.writerows(neural_rows)

    manifest_path.write_text(
        "\n".join(json.dumps(r) for r in manifest_rows) + "\n", encoding="utf-8"
    )
    questions_path.write_text(
        "\n".join(json.dumps(r) for r in question_rows) + "\n", encoding="utf-8"
    )
    return bm25_path, neural_path, manifest_path, questions_path


def test_pairing_and_determinism(tmp_path: Path) -> None:
    bm25_p, neural_p, man_p, q_p = _write_synthetic_inputs(tmp_path, n_clusters=4)
    data = load_and_validate_paired_results(
        bm25_p, neural_p, man_p, q_p, expected_clusters=4
    )
    assert data.n_queries == 16
    assert len(data.clusters) == 4

    s1, d1, r1 = run_paired_cluster_bootstrap(data, replicates=200, seed=42)
    s2, d2, r2 = run_paired_cluster_bootstrap(data, replicates=200, seed=42)
    assert s1 == s2
    assert d1 == d2
    assert np.array_equal(r1["bm25"]["overall"]["recall_at_10"], r2["bm25"]["overall"]["recall_at_10"])


def test_paired_difference_and_ci_calculation(tmp_path: Path) -> None:
    # Constant +0.15 difference across every cluster and language -> exact 0.15 diff with zero-width CI
    bm25_p, neural_p, man_p, q_p = _write_synthetic_inputs(tmp_path, n_clusters=3)
    data = load_and_validate_paired_results(
        bm25_p, neural_p, man_p, q_p, expected_clusters=3
    )
    _, diffs, reps = run_paired_cluster_bootstrap(data, replicates=100, seed=42)
    for row in diffs:
        assert row["observed_difference"] == pytest.approx(0.15, abs=1e-6)
        assert row["ci_lower"] == pytest.approx(0.15, abs=1e-6)
        assert row["ci_upper"] == pytest.approx(0.15, abs=1e-6)
        assert row["interpretation"] == "improvement_over_bm25"

    # Verify cluster preservation: overall replicate equals mean of the 4 language replicates
    for rep_idx in range(100):
        lang_means = [
            reps["model-a"][lang]["mrr"][rep_idx] for lang in LANGUAGES
        ]
        assert reps["model-a"]["overall"]["mrr"][rep_idx] == pytest.approx(
            float(np.mean(lang_means)), abs=1e-9
        )


def test_missing_query_model_pair_fails(tmp_path: Path) -> None:
    bm25_p, neural_p, man_p, q_p = _write_synthetic_inputs(
        tmp_path, n_clusters=3, drop_neural_row=True
    )
    with pytest.raises(ValueError, match="expected 12"):
        load_and_validate_paired_results(
            bm25_p, neural_p, man_p, q_p, expected_clusters=3
        )


def test_duplicate_query_model_pair_fails(tmp_path: Path) -> None:
    bm25_p, neural_p, man_p, q_p = _write_synthetic_inputs(
        tmp_path, n_clusters=3, duplicate_neural_row=True
    )
    with pytest.raises(ValueError, match="Duplicate"):
        load_and_validate_paired_results(
            bm25_p, neural_p, man_p, q_p, expected_clusters=3
        )


def test_incomplete_cluster_languages_fails(tmp_path: Path) -> None:
    bm25_p, neural_p, man_p, q_p = _write_synthetic_inputs(
        tmp_path, n_clusters=3, drop_lang_variant=True
    )
    with pytest.raises(ValueError, match="Expected 12 unique BM25 query IDs"):
        load_and_validate_paired_results(
            bm25_p, neural_p, man_p, q_p, expected_clusters=3
        )
