"""Mocked integration tests for Stage 5.2 frozen snapshot and translation artifacts."""

from __future__ import annotations

import json
import shutil
import urllib.error
from email.message import Message
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import pytest

from experiments.run_benchmark import run_single_experiment
from src.chunking import load_pages
from src.evaluation.cluster_bootstrap import load_and_validate_paired_results
from src.evaluation.snapshot import load_and_validate_snapshot
from src.evaluation.tracker import ExperimentTracker
from src.translation.artifacts import (
    PretranslatedArtifactTranslator,
    export_translation_failures_report,
    generate_translation_artifact,
    load_and_validate_translation_artifact,
)
from src.translation.translator import CachedTranslator, OpenAICompatibleTranslator

ROOT_DIR = Path(__file__).resolve().parents[1]
FROZEN_SNAPSHOT_DIR = ROOT_DIR / "data" / "eval" / "snapshots" / "stage4-v3.1-20261211"
CORPUS_PAGES_PATH = ROOT_DIR / "data" / "processed" / "quality_checked_pages.jsonl"
CORPUS_SHA256 = "067a0813cbdc5195b869fac555a184238b7cee82c137f144ea94625b90517036"


class _FakeResp:
    def __init__(self, payload: dict) -> None:
        self._buf = BytesIO(json.dumps(payload).encode("utf-8"))

    def read(self) -> bytes:
        return self._buf.read()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_frozen_snapshot_exact_124_selection_and_distribution() -> None:
    snap = load_and_validate_snapshot(
        snapshot_dir=FROZEN_SNAPSHOT_DIR,
        pages_path=CORPUS_PAGES_PATH,
        expected_corpus_sha256=CORPUS_SHA256,
    )
    assert snap.version_id == "stage4-v3.1-20261211"
    assert len(snap.all_questions) == 200
    assert len(snap.questions) == 124
    assert snap.n_primary_eval_answerable_clusters == 31
    assert snap.n_primary_eval_unanswerable_clusters == 5
    assert snap.n_excluded_uncertain_clusters == 14
    assert snap.n_identity_en == 31
    assert snap.n_non_english == 93

    # Verify 31/31/31/31 language distribution and no unanswerable/uncertain rows
    lang_counts = {"en": 0, "hi": 0, "te": 0, "hinglish": 0}
    for q in snap.questions:
        assert q["answerable"] is True
        assert not q["base_id"].startswith("UNA-")
        assert not q["base_id"].startswith("AMB-")
        lang_counts[q["question_language"]] += 1
    assert lang_counts == {"en": 31, "hi": 31, "te": 31, "hinglish": 31}


def test_snapshot_checksum_mismatch_and_duplicate_base_id_fail(tmp_path: Path) -> None:
    snap_copy = tmp_path / "snap"
    snap_copy.mkdir()
    for fname in ("snapshot_manifest.json", "questions.jsonl", "benchmark_eligibility_manifest.jsonl"):
        shutil.copy2(FROZEN_SNAPSHOT_DIR / fname, snap_copy / fname)

    # 1. Checksum mismatch
    q_path = snap_copy / "questions.jsonl"
    q_lines = q_path.read_text(encoding="utf-8").splitlines()
    first = json.loads(q_lines[0])
    first["question"] = first["question"] + " "
    q_lines[0] = json.dumps(first, ensure_ascii=False)
    q_path.write_text("\n".join(q_lines) + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Checksum mismatch"):
        load_and_validate_snapshot(snap_copy)

    # 2. Duplicate (base_id, question_language) across both files with updated checksums -> fails Duplicate check
    from src.evaluation.snapshot import sha256_file

    e_path = snap_copy / "benchmark_eligibility_manifest.jsonl"
    e_lines = e_path.read_text(encoding="utf-8").splitlines()

    first_dup = json.loads(q_lines[0])
    second = json.loads(q_lines[1])
    second["base_id"] = first_dup["base_id"]
    second["question_language"] = first_dup["question_language"]
    q_lines[1] = json.dumps(second, ensure_ascii=False)
    q_path.write_text("\n".join(q_lines) + "\n", encoding="utf-8")

    e_second = json.loads(e_lines[1])
    e_second["base_id"] = first_dup["base_id"]
    e_second["question_language"] = first_dup["question_language"]
    e_lines[1] = json.dumps(e_second, ensure_ascii=False)
    e_path.write_text("\n".join(e_lines) + "\n", encoding="utf-8")

    man_path = snap_copy / "snapshot_manifest.json"
    man = json.loads(man_path.read_text(encoding="utf-8"))
    man["checksums_sha256"]["questions.jsonl"] = sha256_file(q_path)
    man["checksums_sha256"]["benchmark_eligibility_manifest.jsonl"] = sha256_file(e_path)
    man_path.write_text(json.dumps(man, indent=2), encoding="utf-8")

    with pytest.raises(ValueError, match="Duplicate"):
        load_and_validate_snapshot(snap_copy)


def test_translation_artifact_export_no_leakage_and_reuse_across_retrievers(tmp_path: Path) -> None:
    snap = load_and_validate_snapshot(FROZEN_SNAPSHOT_DIR)
    pages = load_pages(CORPUS_PAGES_PATH)

    captured_prompts: list[str] = []

    def _mock_urlopen(req, timeout=None):
        payload = json.loads(req.data.decode("utf-8"))
        prompt = payload["messages"][0]["content"]
        captured_prompts.append(prompt)
        return _FakeResp(
            {
                "choices": [
                    {
                        "message": {"content": "Which vaccines are given at birth under UIP?"},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 25, "completion_tokens": 10, "total_tokens": 35},
            }
        )

    inner = OpenAICompatibleTranslator(api_key="test-key", model="gpt-4o-mini")
    cached = CachedTranslator(inner, cache_path=tmp_path / "cache.json")
    artifact_path = tmp_path / "translations.jsonl"

    with patch("urllib.request.urlopen", side_effect=_mock_urlopen) as mock_url:
        art_sum = generate_translation_artifact(
            questions=snap.questions,
            translator=cached,
            output_path=artifact_path,
            snapshot_version=snap.version_id,
        )
        # Exactly 93 API calls (31 en rows are identity pass-through)
        assert mock_url.call_count == 93

    assert art_sum.total_rows == 124
    assert art_sum.n_identity == 31
    assert art_sum.n_translated_ok == 93
    assert art_sum.n_failed == 0

    # Verify zero gold_answer / evidence_text leakage into prompts
    joined_prompts = "\n".join(captured_prompts)
    for q in snap.questions:
        if q.get("gold_answer") and len(q["gold_answer"]) > 15:
            assert q["gold_answer"] not in joined_prompts
        if q.get("evidence_text") and len(q["evidence_text"]) > 20:
            assert q["evidence_text"] not in joined_prompts

    # Immutability check: overwrite=False refuses to overwrite existing artifact
    with pytest.raises(FileExistsError, match="already exists"):
        generate_translation_artifact(snap.questions, cached, artifact_path, overwrite=False)

    # Validate artifact directly
    records = load_and_validate_translation_artifact(artifact_path, snap.questions, snap.version_id)
    assert len(records) == 124

    # Reuse identical translated queries across BM25 and dense retrievers with ZERO API calls
    tracker = ExperimentTracker(output_dir=tmp_path / "results", use_wandb=False)
    with patch("urllib.request.urlopen", side_effect=AssertionError("No API calls allowed!")):
        bm25_sum = run_single_experiment(
            exp={
                "name": "s5_bm25_real_mt",
                "strategy": "bm25",
                "chunking_strategy": "fixed_token",
                "chunk_size": 512,
                "overlap": 64,
                "embedder": "none",
                "translator": "pretranslated_file",
                "translations_path": str(artifact_path),
                "reranker": "none",
                "generator": "none",
            },
            pages=pages,
            questions=snap.questions,
            top_k=10,
            tracker=tracker,
            snapshot_version=snap.version_id,
            expected_chunks=529,
        )
        dense_sum = run_single_experiment(
            exp={
                "name": "s5_dense_real_mt",
                "strategy": "dense",
                "chunking_strategy": "fixed_token",
                "chunk_size": 512,
                "overlap": 64,
                "embedder": "hashing-ngram-768",
                "translator": "pretranslated_file",
                "translations_path": str(artifact_path),
                "reranker": "none",
                "generator": "none",
            },
            pages=pages,
            questions=snap.questions,
            top_k=10,
            tracker=tracker,
            snapshot_version=snap.version_id,
            expected_chunks=529,
        )

    assert bm25_sum["n_queries_total"] == 124
    assert bm25_sum["n_retrieval_scored"] == 124
    assert bm25_sum["n_translation_identity"] == 31
    assert bm25_sum["n_translation_success"] == 93
    assert bm25_sum["n_translation_failed"] == 0
    assert bm25_sum["translation_cost_status"] == "complete"
    assert dense_sum["n_retrieval_scored"] == 124

    # Verify identical translated queries were fed to both systems
    pre_tr = PretranslatedArtifactTranslator(artifact_path, snap.questions, snap.version_id)
    for q in snap.questions:
        r = pre_tr.translate_question(q)
        if q["question_language"] == "en":
            assert r.is_identity is True
        else:
            assert r.translated_text == "Which vaccines are given at birth under UIP?"


def test_artifact_metadata_validation_rejects_tampering(tmp_path: Path) -> None:
    snap = load_and_validate_snapshot(FROZEN_SNAPSHOT_DIR)
    inner = OpenAICompatibleTranslator(api_key="test-key", model="gpt-4o-mini")
    art_path = tmp_path / "translations.jsonl"

    with patch(
        "urllib.request.urlopen",
        return_value=_FakeResp(
            {
                "choices": [{"message": {"content": "Translated text"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            }
        ),
    ):
        generate_translation_artifact(snap.questions, inner, art_path, snap.version_id)

    # Tamper with source_text on row 0
    lines = art_path.read_text(encoding="utf-8").splitlines()
    row0 = json.loads(lines[0])
    row0["source_text"] = "tampered question"
    lines[0] = json.dumps(row0, ensure_ascii=False)
    tampered_path = tmp_path / "tampered.jsonl"
    tampered_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="source_text mismatch"):
        load_and_validate_translation_artifact(tampered_path, snap.questions, snap.version_id)


def test_translation_failure_and_unknown_cost_accounting(tmp_path: Path) -> None:
    snap = load_and_validate_snapshot(FROZEN_SNAPSHOT_DIR)
    pages = load_pages(CORPUS_PAGES_PATH)

    call_idx = [0]

    def _fail_first_non_en(req, timeout=None):
        call_idx[0] += 1
        if call_idx[0] == 1:
            raise urllib.error.HTTPError(
                url="https://api.openai.com/v1/chat/completions",
                code=400,
                msg="Bad Request",
                hdrs=Message(),
                fp=BytesIO(b"{}"),
            )
        # Missing usage -> unknown cost (None, never 0.0)
        return _FakeResp({"choices": [{"message": {"content": "Translated query"}}]})

    inner = OpenAICompatibleTranslator(api_key="test-key", model="gpt-4o-mini", max_retries=0)
    art_path = tmp_path / "partial_fail.jsonl"
    with patch("urllib.request.urlopen", side_effect=_fail_first_non_en):
        art_sum = generate_translation_artifact(snap.questions, inner, art_path, snap.version_id)

    assert art_sum.total_rows == 124
    assert art_sum.n_identity == 31
    assert art_sum.n_translated_ok == 92
    assert art_sum.n_failed == 1
    assert art_sum.failures_report_path is not None
    assert art_sum.failures_report_path.exists()

    diag_rows = export_translation_failures_report(art_path, tmp_path / "diag_failures.jsonl")
    assert len(diag_rows) == 1
    assert diag_rows[0]["status"] == "failed"

    # Primary evaluation MUST reject incomplete translation artifacts
    with pytest.raises(ValueError, match="Incomplete translation artifact"):
        load_and_validate_translation_artifact(art_path, snap.questions, snap.version_id)

    with pytest.raises(ValueError, match="Incomplete translation artifact"):
        PretranslatedArtifactTranslator(art_path, snap.questions, snap.version_id)

    tracker = ExperimentTracker(output_dir=tmp_path / "results", use_wandb=False)
    with pytest.raises(ValueError, match="Incomplete translation artifact"):
        run_single_experiment(
            exp={
                "name": "s5_bm25_primary_rejects_partial",
                "strategy": "bm25",
                "chunking_strategy": "fixed_token",
                "chunk_size": 512,
                "overlap": 64,
                "embedder": "none",
                "translator": "pretranslated_file",
                "translations_path": str(art_path),
                "reranker": "none",
                "generator": "none",
            },
            pages=pages,
            questions=snap.questions,
            top_k=10,
            tracker=tracker,
            snapshot_version=snap.version_id,
            expected_chunks=529,
        )

    # Diagnostic mode (allow_incomplete_translation=True) skips failed row without scoring it
    summary = run_single_experiment(
        exp={
            "name": "s5_bm25_partial_fail_diag",
            "strategy": "bm25",
            "chunking_strategy": "fixed_token",
            "chunk_size": 512,
            "overlap": 64,
            "embedder": "none",
            "translator": "pretranslated_file",
            "translations_path": str(art_path),
            "allow_incomplete_translation": True,
            "reranker": "none",
            "generator": "none",
        },
        pages=pages,
        questions=snap.questions,
        top_k=10,
        tracker=tracker,
        snapshot_version=snap.version_id,
        expected_chunks=529,
    )

    assert (tmp_path / "results" / "s5_bm25_partial_fail_diag_translation_failures.jsonl").exists()
    assert summary["n_queries_total"] == 124
    assert summary["n_retrieval_scored"] == 123
    assert summary["n_translation_failed"] == 1
    assert summary["n_translation_identity"] == 31
    assert summary["n_translation_success"] == 92
    # Unknown cost must NOT be treated as 0.0
    assert summary["translation_cost_usd"] is None
    assert summary["n_translation_cost_unknown"] == 92
    assert summary["translation_cost_status"] == "unknown"

    # Unknown translator mode must raise ValueError (never silently default to oracle)
    with pytest.raises(ValueError, match="Unknown translator mode"):
        run_single_experiment(
            exp={
                "name": "bad_translator",
                "strategy": "bm25",
                "chunking_strategy": "fixed_token",
                "chunk_size": 512,
                "overlap": 64,
                "embedder": "none",
                "translator": "unexpected_mode",
            },
            pages=pages,
            questions=snap.questions,
            top_k=10,
            tracker=tracker,
        )


def test_cluster_bootstrap_rejects_incomplete_clusters_and_corpus_checksum_policy(tmp_path: Path) -> None:
    import csv
    import yaml

    # 1. Stage 5 config explicitly supplies the expected corpus checksum
    cfg = yaml.safe_load((ROOT_DIR / "configs" / "experiments_stage5.yaml").read_text(encoding="utf-8"))
    assert cfg["corpus_sha256"] == CORPUS_SHA256

    # 2. Missing corpus checksum raises when require_corpus_checksum=True
    with pytest.raises(ValueError, match="expected_corpus_sha256 is required"):
        load_and_validate_snapshot(
            snapshot_dir=FROZEN_SNAPSHOT_DIR,
            pages_path=CORPUS_PAGES_PATH,
            expected_corpus_sha256=None,
            require_corpus_checksum=True,
        )

    # 3. cluster_bootstrap rejects incomplete (123-row) or non-numeric metric CSVs
    snap = load_and_validate_snapshot(FROZEN_SNAPSHOT_DIR)
    bm25_csv = tmp_path / "bm25.csv"
    mt_csv = tmp_path / "mt.csv"
    rows_bm25 = []
    rows_mt = []
    for q in snap.questions:
        rows_bm25.append(
            {
                "query_id": q["question_id"],
                "base_id": q["base_id"],
                "lang": q["question_language"],
                "recall_at_5": 1.0,
                "recall_at_10": 1.0,
                "mrr": 1.0,
                "ndcg_at_10": 1.0,
            }
        )
        rows_mt.append(
            {
                "query_id": q["question_id"],
                "base_id": q["base_id"],
                "lang": q["question_language"],
                "model_id": "real_mt",
                "recall_at_5": 1.0,
                "recall_at_10": 1.0,
                "mrr": 1.0,
                "ndcg_at_10": 1.0,
            }
        )

    with open(bm25_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_bm25[0].keys()))
        w.writeheader()
        w.writerows(rows_bm25)

    # Drop 1 row -> 123 rows -> rejected by paired bootstrap
    with open(mt_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_mt[0].keys()))
        w.writeheader()
        w.writerows(rows_mt[:-1])

    with pytest.raises(ValueError, match="expected 124"):
        load_and_validate_paired_results(
            bm25_csv=bm25_csv,
            neural_csv=mt_csv,
            manifest_jsonl=FROZEN_SNAPSHOT_DIR / "benchmark_eligibility_manifest.jsonl",
            questions_jsonl=FROZEN_SNAPSHOT_DIR / "questions.jsonl",
            expected_clusters=31,
        )

    # Restore 124 rows but set one metric to empty string -> must fail, never treat as 0.0
    rows_mt[-1]["recall_at_10"] = ""
    with open(mt_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_mt[0].keys()))
        w.writeheader()
        w.writerows(rows_mt)

    with pytest.raises(ValueError, match="could not convert string to float"):
        load_and_validate_paired_results(
            bm25_csv=bm25_csv,
            neural_csv=mt_csv,
            manifest_jsonl=FROZEN_SNAPSHOT_DIR / "benchmark_eligibility_manifest.jsonl",
            questions_jsonl=FROZEN_SNAPSHOT_DIR / "questions.jsonl",
            expected_clusters=31,
        )
