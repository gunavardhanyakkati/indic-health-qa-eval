"""Controlled human-validation workflow for indic-health-qa-eval.

Supports:
  - Separate 6-dimension assessment for English base questions.
  - Separate 5-dimension assessment for Hindi, Telugu, and Hinglish variants.
  - Append-only JSONL review logs (never mutating questions.jsonl).
  - Multi-reviewer disagreement preservation and documented resolution.
  - Status reporting (coverage, disagreements, PDF-inspection & translation flags).
"""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VALID_ASSESSMENT_VALUES = {"yes", "no", "uncertain"}
VALID_DECISIONS = {"approved", "needs_revision", "uncertain"}
MULTILINGUAL_LANGUAGES = {"hi", "te", "hinglish"}

ENGLISH_DIMENSIONS = (
    "question_clear_and_unambiguous",
    "evidence_supports_question",
    "gold_answer_supported_by_evidence",
    "gold_answer_complete",
    "answerability_label_correct",
    "source_and_page_appropriate",
)

MULTILINGUAL_DIMENSIONS = (
    "semantic_equivalence_to_en",
    "terminology_preserved",
    "grammatical_clarity_and_naturalness",
    "introduces_new_ambiguity",
    "gold_answer_consistent_with_en",
)

PDF_INSPECTION_BASE_IDS = [
    "IMM-011",
    "IMM-013",
    "DRTB-008",
    "DRTB-010",
    "WHOT-002",
    "AMB-001",
    "AMB-002",
    "AMB-003",
    "AMB-004",
    "AMB-005",
    "AMB-006",
    "AMB-007",
    "AMB-008",
    "AMB-009",
    "AMB-010",
]


def _validate_dimensions(
    assessments: dict[str, str],
    expected_keys: tuple[str, ...],
) -> None:
    missing = set(expected_keys) - set(assessments.keys())
    extra = set(assessments.keys()) - set(expected_keys)
    if missing:
        raise ValueError(f"Missing assessment dimensions: {sorted(missing)}")
    if extra:
        raise ValueError(f"Unexpected assessment dimensions: {sorted(extra)}")
    for k, v in assessments.items():
        if v not in VALID_ASSESSMENT_VALUES:
            raise ValueError(
                f"Invalid assessment value for {k}: {v!r} "
                f"(expected one of {sorted(VALID_ASSESSMENT_VALUES)})"
            )


def append_review_record(
    log_path: Path,
    base_id: str,
    language: str,
    reviewer_id: str,
    assessments: dict[str, str],
    decision: str,
    comments: str = "",
    is_example: bool = False,
) -> dict[str, Any]:
    """Validate and append a reviewer assessment record to a separate JSONL file."""
    if not reviewer_id.strip():
        raise ValueError("reviewer_id must be non-empty")
    if decision not in VALID_DECISIONS:
        raise ValueError(
            f"Invalid decision {decision!r}; expected one of {sorted(VALID_DECISIONS)}"
        )

    if language == "en":
        _validate_dimensions(assessments, ENGLISH_DIMENSIONS)
    elif language in MULTILINGUAL_LANGUAGES:
        _validate_dimensions(assessments, MULTILINGUAL_DIMENSIONS)
    else:
        raise ValueError(f"Unsupported review language: {language!r}")

    entry: dict[str, Any] = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "base_id": base_id,
        "language": language,
        "question_id": f"{base_id}-{language}",
        "reviewer_id": reviewer_id,
        "assessments": assessments,
        "decision": decision,
        "comments": comments,
        "is_example": is_example,
    }
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def append_resolution_record(
    resolution_path: Path,
    base_id: str,
    language: str,
    resolved_by: str,
    final_decision: str,
    resolution_notes: str,
) -> dict[str, Any]:
    """Document an explicit resolution for conflicting reviewer assessments."""
    if final_decision not in VALID_DECISIONS:
        raise ValueError(f"Invalid final_decision: {final_decision!r}")
    if not resolution_notes.strip():
        raise ValueError("resolution_notes must be non-empty to resolve a conflict")
    if not resolved_by.strip():
        raise ValueError("resolved_by must be non-empty")

    entry = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "base_id": base_id,
        "language": language,
        "question_id": f"{base_id}-{language}",
        "resolved_by": resolved_by,
        "final_decision": final_decision,
        "resolution_notes": resolution_notes,
    }
    resolution_path.parent.mkdir(parents=True, exist_ok=True)
    with open(resolution_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def summarize_reviews(
    questions: list[dict[str, Any]],
    review_records: list[dict[str, Any]],
    resolutions: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compute review coverage, disagreements, and verification status.

    Excludes records marked is_example=True from real review counts.
    A record is only independently_verified if >= 2 distinct reviewers both
    chose 'approved' without conflict, or a conflict has a documented resolution
    with final_decision == 'approved'.
    """
    real_reviews = [r for r in review_records if not r.get("is_example", False)]
    res_by_qid: dict[str, dict[str, Any]] = {}
    for res in (resolutions or []):
        res_by_qid[res["question_id"]] = res

    reviews_by_qid: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in real_reviews:
        reviews_by_qid[r["question_id"]].append(r)

    all_qids = [q["question_id"] for q in questions]
    all_base_ids = sorted({q["base_id"] for q in questions})

    per_lang: dict[str, dict[str, int]] = {
        lang: {"total": 0, "reviewed": 0, "approved": 0, "needs_revision": 0, "uncertain": 0, "independently_verified": 0}
        for lang in ("en", "hi", "te", "hinglish")
    }

    disagreements: list[dict[str, Any]] = []
    not_reviewed_qids: list[str] = []

    for q in questions:
        qid = q["question_id"]
        lang = q["question_language"]
        per_lang[lang]["total"] += 1

        recs = reviews_by_qid.get(qid, [])
        if not recs:
            not_reviewed_qids.append(qid)
            continue

        per_lang[lang]["reviewed"] += 1
        decisions = {r["decision"] for r in recs}
        distinct_reviewers = {r["reviewer_id"] for r in recs}

        if len(decisions) > 1:
            resolved = qid in res_by_qid
            disagreements.append(
                {
                    "question_id": qid,
                    "decisions": sorted(decisions),
                    "reviewers": sorted(distinct_reviewers),
                    "resolved": resolved,
                }
            )
            if resolved:
                final_dec = res_by_qid[qid]["final_decision"]
                per_lang[lang][final_dec] += 1
                if final_dec == "approved" and len(distinct_reviewers) >= 2:
                    per_lang[lang]["independently_verified"] += 1
        else:
            only_dec = next(iter(decisions))
            per_lang[lang][only_dec] += 1
            if only_dec == "approved" and len(distinct_reviewers) >= 2:
                per_lang[lang]["independently_verified"] += 1

    en_reviewed_bases = {
        q["base_id"]
        for q in questions
        if q["question_language"] == "en" and q["question_id"] in reviews_by_qid
    }
    translation_re_review_ids = [
        q["question_id"] for q in questions if q.get("translation_re_review_required")
    ]

    return {
        "total_base_questions": len(all_base_ids),
        "total_records": len(all_qids),
        "base_questions_reviewed_en": len(en_reviewed_bases),
        "base_questions_unreviewed_en": len(all_base_ids) - len(en_reviewed_bases),
        "per_language": per_lang,
        "disagreements": disagreements,
        "unresolved_disagreements": [d for d in disagreements if not d["resolved"]],
        "pdf_inspection_base_ids": PDF_INSPECTION_BASE_IDS,
        "translation_re_review_ids": translation_re_review_ids,
        "not_reviewed_count": len(not_reviewed_qids),
        "not_reviewed_sample": not_reviewed_qids[:20],
    }


def format_status_report(summary: dict[str, Any]) -> str:
    """Render a Markdown human-validation status report."""
    lines = [
        "# Human Validation Status Report — `indic-health-qa-eval`",
        "",
        "> [!WARNING]",
        "> - All records in `data/eval/questions.jsonl` retain `review_status: \"pending_human_validation\"`.",
        "> - `DOC-002` (*Anemia Mukt Bharat Abhiyaan Operational Guidelines*, June 2026 candidate) was sourced from a Studocu-labelled PDF and remains **unverified** against an official government source.",
        "> - This benchmark is for research evaluation only and is **not** clinically validated.",
        "",
        "## 1. Overall Coverage",
        f"- **Total base questions:** {summary['total_base_questions']} ({summary['total_records']} language records)",
        f"- **Base questions reviewed (English):** {summary['base_questions_reviewed_en']}",
        f"- **Base questions awaiting English review:** {summary['base_questions_unreviewed_en']}",
        f"- **Total language records not yet reviewed:** {summary['not_reviewed_count']} / {summary['total_records']}",
        f"- **Reviewer disagreements:** {len(summary['disagreements'])} (unresolved: {len(summary['unresolved_disagreements'])})",
        "",
        "## 2. Per-Language Coverage",
        "| Language | Total | Reviewed | Approved | Needs Revision | Uncertain | Independently Verified (>=2 reviewers) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for lang in ("en", "hi", "te", "hinglish"):
        m = summary["per_language"][lang]
        lines.append(
            f"| `{lang}` | {m['total']} | {m['reviewed']} | {m['approved']} | "
            f"{m['needs_revision']} | {m['uncertain']} | {m['independently_verified']} |"
        )

    lines.extend([
        "",
        "## 3. IDs Awaiting Original-PDF Visual Inspection",
        ", ".join(f"`{bid}`" for bid in summary["pdf_inspection_base_ids"]),
        "",
        "## 4. IDs Requiring Translation Re-Review / Correction",
        ", ".join(f"`{qid}`" for qid in summary["translation_re_review_ids"]) or "_None_",
        "",
        "## 5. Reviewer Disagreements",
    ])
    if summary["disagreements"]:
        for d in summary["disagreements"]:
            lines.append(
                f"- `{d['question_id']}`: decisions={d['decisions']}, "
                f"reviewers={d['reviewers']}, resolved={d['resolved']}"
            )
    else:
        lines.append("- _No reviewer disagreements recorded yet._")

    return "\n".join(lines) + "\n"
