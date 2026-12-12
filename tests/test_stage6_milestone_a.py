"""Unit tests for Stage 6 Milestone A retrieval context materialization & parity checks."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from scripts.run_stage6_milestone_a_bm25 import (
    SNAPSHOT_DIR,
    load_primary_144_questions,
    verify_stage5_parity,
)
from src.evaluation.snapshot import load_and_validate_snapshot


def test_load_primary_144_questions() -> None:
    snap = load_and_validate_snapshot(snapshot_dir=SNAPSHOT_DIR)
    primary = load_primary_144_questions(SNAPSHOT_DIR, snap.all_questions)
    assert len(primary) == 144
    ans = [q for q in primary if q.get("answerable", False)]
    una = [q for q in primary if not q.get("answerable", False)]
    assert len(ans) == 124
    assert len(una) == 20


def test_verify_stage5_parity_detects_mismatch(tmp_path: Path) -> None:
    ref_csv = tmp_path / "ref.csv"
    with open(ref_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["system_id", "query_id", "recall_at_5", "recall_at_10", "mrr", "ndcg_at_10"],
        )
        w.writeheader()
        w.writerow(
            {
                "system_id": "bm25_native",
                "query_id": "IMM-001-en",
                "recall_at_5": 1.0,
                "recall_at_10": 1.0,
                "mrr": 1.0,
                "ndcg_at_10": 1.0,
            }
        )

    good = [
        {
            "system_id": "bm25_native",
            "query_id": "IMM-001-en",
            "recall_at_5": 1.0,
            "recall_at_10": 1.0,
            "mrr": 1.0,
            "ndcg_at_10": 1.0,
        }
    ]
    assert verify_stage5_parity(good, ref_csv) == 0.0

    bad = [
        {
            **good[0],
            "mrr": 0.5,
        }
    ]
    with pytest.raises(ValueError, match="Stage 5 parity failed"):
        verify_stage5_parity(bad, ref_csv)


def test_bm25_top10_contexts_artifact_schema() -> None:
    ctx_path = (
        Path(__file__).resolve().parents[1]
        / "experiments"
        / "results_v5_stage6"
        / "retrieval_contexts"
        / "bm25_top10_contexts.jsonl"
    )
    assert ctx_path.exists(), "bm25_top10_contexts.jsonl must be generated"
    rows = [json.loads(line) for line in ctx_path.read_text(encoding="utf-8").splitlines() if line]
    assert len(rows) >= 381
    sample = rows[0]
    for key in (
        "snapshot_version",
        "system_id",
        "retriever",
        "condition",
        "retrieval_config",
        "query_id",
        "base_id",
        "lang",
        "retrieved_chunks",
    ):
        assert key in sample
    assert len(sample["retrieved_chunks"]) == 10
    chunk0 = sample["retrieved_chunks"][0]
    for ckey in ("rank", "score", "chunk_id", "doc_id", "source_page_numbers", "chunk_text"):
        assert ckey in chunk0
