"""End-to-end smoke test for the config-driven benchmark runner."""

from __future__ import annotations

import json
from pathlib import Path

from experiments.run_benchmark import run_single_experiment
from src.chunking import load_pages
from src.evaluation.tracker import ExperimentTracker

ROOT_DIR = Path(__file__).resolve().parents[1]


def test_benchmark_runner_end_to_end_smoke(tmp_path) -> None:
    pages = load_pages(ROOT_DIR / "data" / "processed" / "quality_checked_pages.jsonl")
    with open(ROOT_DIR / "data" / "eval" / "pilot_questions.jsonl", encoding="utf-8") as f:
        questions = [json.loads(l) for l in f if l.strip()]

    tracker = ExperimentTracker(output_dir=tmp_path, use_wandb=False)
    exp = {
        "name": "smoke_hybrid",
        "strategy": "hybrid_rrf",
        "chunking_strategy": "fixed_token",
        "chunk_size": 512,
        "overlap": 64,
        "embedder": "hashing-ngram-768",
        "translator": "oracle_paired_en",
        "reranker": "lexical-overlap-reranker",
        "generator": "extractive-safe-baseline",
    }
    summary = run_single_experiment(exp, pages, questions, top_k=10, tracker=tracker)
    assert summary["n_chunks"] == 529
    assert 0.0 <= summary["recall_at_10"] <= 1.0
    assert summary["gen_abstention_acc"] >= 0.0
    csv_path = tracker.save_summary()
    assert csv_path.exists()
