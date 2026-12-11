"""Unit tests for the evaluation dataset and validator."""

from __future__ import annotations

import json
from pathlib import Path

from scripts.review_dataset import record_review_decision
from scripts.validate_dataset import (
    check_near_duplicate_questions,
    load_active_doc_ids,
    load_page_lookup,
    load_page_quality_lookup,
    validate_file,
    validate_records,
)

ROOT_DIR = Path(__file__).resolve().parents[1]
QUESTIONS_PATH = ROOT_DIR / "data" / "eval" / "questions.jsonl"
PILOT_PATH = ROOT_DIR / "data" / "eval" / "pilot_questions.jsonl"


def test_questions_dataset_valid() -> None:
    assert QUESTIONS_PATH.exists(), "questions.jsonl must exist"
    errors = validate_file(QUESTIONS_PATH)
    assert errors == [], f"Validation errors: {errors}"

    records = [json.loads(l) for l in open(QUESTIONS_PATH, encoding="utf-8") if l.strip()]
    assert len(records) == 200
    answerable = [r for r in records if r["answerable"]]
    unanswerable = [r for r in records if not r["answerable"]]
    assert len(answerable) == 180
    assert len(unanswerable) == 20


def test_pilot_dataset_valid() -> None:
    assert PILOT_PATH.exists(), "pilot_questions.jsonl must exist"
    errors = validate_file(PILOT_PATH)
    assert errors == [], f"Validation errors: {errors}"

    records = [json.loads(l) for l in open(PILOT_PATH, encoding="utf-8") if l.strip()]
    assert len(records) == 24


def test_validator_catches_bad_records() -> None:
    active_docs = load_active_doc_ids()
    page_lookup = load_page_lookup()

    bad = [
        {
            "question_id": "BAD-1",
            "base_id": "BAD",
            "doc_id": "DOC-999",
            "topic": "test",
            "question_language": "fr",
            "question": "Q?",
            "gold_answer": "A",
            "evidence_pages": [999],
            "evidence_text": "nonexistent text",
            "answerable": True,
            "review_status": "pending_human_validation",
        }
    ]
    errors = validate_records(bad, active_docs, page_lookup, require_all_languages=True)
    assert any("invalid question_language" in e for e in errors)
    assert any("invalid or inactive doc_id" in e for e in errors)
    assert any("expected languages" in e for e in errors)


def test_near_duplicate_and_review_log(tmp_path) -> None:
    recs = [
        {"base_id": "A", "question_language": "en", "question": "What temperature should ILR maintain?"},
        {"base_id": "B", "question_language": "en", "question": "What temperature should ILR maintain?"},
    ]
    dups = check_near_duplicate_questions(recs, threshold=0.8)
    assert len(dups) == 1

    log_file = tmp_path / "review_log.jsonl"
    entry = record_review_decision("IMM-001", "tester", "needs_revision", "Check Hindi phrasing", log_path=log_file)
    assert entry["review_status"] == "needs_revision"
    assert log_file.exists()
