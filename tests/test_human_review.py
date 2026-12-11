"""Unit tests for Stage 3 human-validation workflow and review-log integrity."""

from __future__ import annotations

import pytest

from src.evaluation.human_review import (
    ENGLISH_DIMENSIONS,
    MULTILINGUAL_DIMENSIONS,
    append_resolution_record,
    append_review_record,
    format_status_report,
    load_jsonl,
    summarize_reviews,
)


def _ok_en_assessments() -> dict[str, str]:
    return {d: "yes" for d in ENGLISH_DIMENSIONS}


def _ok_multi_assessments() -> dict[str, str]:
    return {
        "semantic_equivalence_to_en": "yes",
        "terminology_preserved": "yes",
        "grammatical_clarity_and_naturalness": "yes",
        "introduces_new_ambiguity": "no",
        "gold_answer_consistent_with_en": "yes",
    }


def _sample_questions() -> list[dict]:
    return [
        {
            "question_id": "IMM-001-en",
            "base_id": "IMM-001",
            "question_language": "en",
            "review_status": "pending_human_validation",
        },
        {
            "question_id": "IMM-001-hi",
            "base_id": "IMM-001",
            "question_language": "hi",
            "review_status": "pending_human_validation",
            "translation_re_review_required": True,
        },
        {
            "question_id": "IMM-001-te",
            "base_id": "IMM-001",
            "question_language": "te",
            "review_status": "pending_human_validation",
        },
        {
            "question_id": "IMM-001-hinglish",
            "base_id": "IMM-001",
            "question_language": "hinglish",
            "review_status": "pending_human_validation",
        },
    ]


def test_dimension_validation_and_invalid_inputs(tmp_path) -> None:
    log = tmp_path / "en_reviews.jsonl"
    # Missing dimensions must fail
    with pytest.raises(ValueError, match="Missing assessment dimensions"):
        append_review_record(log, "IMM-001", "en", "rev1", {"question_clear_and_unambiguous": "yes"}, "approved")

    # Invalid decision must fail
    with pytest.raises(ValueError, match="Invalid decision"):
        append_review_record(log, "IMM-001", "en", "rev1", _ok_en_assessments(), "verified_auto")

    # Invalid assessment value must fail
    bad_dim = _ok_multi_assessments()
    bad_dim["terminology_preserved"] = "maybe"
    with pytest.raises(ValueError, match="Invalid assessment value"):
        append_review_record(log, "IMM-001", "hi", "rev1", bad_dim, "approved")


def test_single_reviewer_cannot_independently_verify(tmp_path) -> None:
    log = tmp_path / "en_reviews.jsonl"
    append_review_record(log, "IMM-001", "en", "rev1", _ok_en_assessments(), "approved", "looks good")
    summary = summarize_reviews(_sample_questions(), load_jsonl(log))
    assert summary["per_language"]["en"]["reviewed"] == 1
    assert summary["per_language"]["en"]["approved"] == 1
    assert summary["per_language"]["en"]["independently_verified"] == 0

    # Adding a second distinct approving reviewer achieves independent verification
    append_review_record(log, "IMM-001", "en", "rev2", _ok_en_assessments(), "approved", "confirmed")
    summary2 = summarize_reviews(_sample_questions(), load_jsonl(log))
    assert summary2["per_language"]["en"]["independently_verified"] == 1


def test_disagreement_preserved_and_requires_documented_resolution(tmp_path) -> None:
    log = tmp_path / "multi_reviews.jsonl"
    res_log = tmp_path / "resolutions.jsonl"

    append_review_record(log, "IMM-001", "hi", "rev1", _ok_multi_assessments(), "approved", "ok")
    append_review_record(log, "IMM-001", "hi", "rev2", _ok_multi_assessments(), "needs_revision", "typo in Hindi")

    summary = summarize_reviews(_sample_questions(), load_jsonl(log))
    assert len(summary["disagreements"]) == 1
    assert len(summary["unresolved_disagreements"]) == 1

    # Resolution requires non-empty notes
    with pytest.raises(ValueError, match="resolution_notes"):
        append_resolution_record(res_log, "IMM-001", "hi", "adjudicator", "needs_revision", "")

    append_resolution_record(
        res_log, "IMM-001", "hi", "adjudicator", "needs_revision", "Confirmed Hindi phrasing needs update."
    )
    summary_resolved = summarize_reviews(_sample_questions(), load_jsonl(log), load_jsonl(res_log))
    assert len(summary_resolved["unresolved_disagreements"]) == 0
    assert summary_resolved["per_language"]["hi"]["needs_revision"] == 1


def test_examples_excluded_and_report_renders(tmp_path) -> None:
    log = tmp_path / "en_reviews.jsonl"
    append_review_record(
        log, "IMM-001", "en", "EXAMPLE_1", _ok_en_assessments(), "approved", "example", is_example=True
    )
    summary = summarize_reviews(_sample_questions(), load_jsonl(log))
    assert summary["base_questions_reviewed_en"] == 0
    md = format_status_report(summary)
    assert "pending_human_validation" in md
    assert "DOC-002" in md
    assert "IMM-001-hi" in md
