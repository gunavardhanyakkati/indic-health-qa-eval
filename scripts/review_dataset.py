"""Human-validation CLI workflow for indic-health-qa-eval.

Keeps data/eval/questions.jsonl strictly read-only. Reviewer assessments are
appended to separate JSONL logs under data/eval/reviews/.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.evaluation.human_review import (
    ENGLISH_DIMENSIONS,
    MULTILINGUAL_DIMENSIONS,
    VALID_ASSESSMENT_VALUES,
    VALID_DECISIONS,
    append_resolution_record,
    append_review_record,
    format_status_report,
    load_jsonl,
    summarize_reviews,
)

QUESTIONS_PATH = ROOT_DIR / "data" / "eval" / "questions.jsonl"
PAGES_PATH = ROOT_DIR / "data" / "processed" / "quality_checked_pages.jsonl"
REVIEW_LOG_PATH = ROOT_DIR / "data" / "eval" / "review_log.jsonl"
REVIEWS_DIR = ROOT_DIR / "data" / "eval" / "reviews"
EN_REVIEWS_PATH = REVIEWS_DIR / "en_reviews.jsonl"
MULTI_REVIEWS_PATH = REVIEWS_DIR / "multilingual_reviews.jsonl"
RESOLUTIONS_PATH = REVIEWS_DIR / "resolutions.jsonl"
REVIEW_SHEET_PATH = ROOT_DIR / "data" / "eval" / "review_sheet.md"
STATUS_REPORT_PATH = ROOT_DIR / "reports" / "human_validation_status.md"


def load_grouped_questions(path: Path = QUESTIONS_PATH) -> dict[str, list[dict[str, Any]]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rec = json.loads(line)
                groups[rec["base_id"]].append(rec)
    return dict(groups)


def load_page_records(path: Path = PAGES_PATH) -> dict[tuple[str, int], dict[str, Any]]:
    lookup: dict[tuple[str, int], dict[str, Any]] = {}
    if not path.exists():
        return lookup
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rec = json.loads(line)
                lookup[(rec["doc_id"], rec["pdf_page_number"])] = rec
    return lookup


def export_review_sheet(
    groups: dict[str, list[dict[str, Any]]],
    page_records: dict[tuple[str, int], dict[str, Any]],
    out_path: Path = REVIEW_SHEET_PATH,
) -> Path:
    """Export a structured Markdown review sheet grouped by base_id."""
    lines = [
        "# Human Review Sheet — `indic-health-qa-eval`",
        "",
        "All items below are currently `pending_human_validation`. "
        "Hindi (`hi`), Telugu (`te`), and Hinglish (`hinglish`) variants are "
        "`machine_generated_pending_human_review` until reviewed by a competent speaker.",
        "",
    ]

    for base_id, variants in groups.items():
        ref = variants[0]
        doc_id = ref.get("doc_id")
        pages = ref.get("evidence_pages", [])
        q_statuses = [
            page_records.get((doc_id, p), {})
            .get("quality_metadata", {})
            .get("quality_status", "unknown")
            for p in pages
        ] if doc_id and pages else ["n/a"]

        lines.extend([
            f"## {base_id} (`{ref['topic']}` | answerable={ref['answerable']})",
            f"- **Source:** `{doc_id}` | **Pages:** `{pages}` | **Page Quality:** `{q_statuses}`",
            f"- **Review Status:** `{ref['review_status']}`",
            f"- **Gold Answer:** {ref['gold_answer']}",
            f"- **Evidence Snippet:** `{ref['evidence_text'] or 'N/A (unanswerable)'}`",
            "",
        ])
        for v in variants:
            lines.append(
                f"  - **`{v['question_language']}`** (`{v.get('translation_status', 'unknown')}`): "
                f"{v['question']}"
            )
        if doc_id and pages:
            lines.append("")
            lines.append("**Complete Source Page Passage(s) (`text_cleaned`):**")
            for p in pages:
                pr = page_records.get((doc_id, p), {})
                qs = pr.get("quality_metadata", {}).get("quality_status", "unknown")
                full_txt = pr.get("text_cleaned", "").strip()
                lines.extend([
                    f"- **{doc_id} | PDF Page {p}** (`{qs}`):",
                    "```text",
                    full_txt,
                    "```",
                ])
        lines.append("")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def record_review_decision(
    base_id: str,
    reviewer: str,
    status: str,
    comments: str,
    log_path: Path = REVIEW_LOG_PATH,
) -> dict[str, Any]:
    if status not in {"pending_human_validation", "approved", "needs_revision"}:
        raise ValueError(f"Invalid review status: {status}")
    entry = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "base_id": base_id,
        "reviewer": reviewer,
        "review_status": status,
        "comments": comments,
    }
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def _prompt_choice(label: str, valid: set[str]) -> str:
    opts = "/".join(sorted(valid))
    while True:
        val = input(f"  {label} [{opts}]: ").strip().lower()
        if val in valid:
            return val
        print(f"  Invalid choice {val!r}. Choose from {opts}.")


def run_english_review(
    groups: dict[str, list[dict[str, Any]]],
    reviewer_id: str,
    base_id_filter: str | None = None,
) -> None:
    prior = load_jsonl(EN_REVIEWS_PATH)
    prior_by_bid = defaultdict(list)
    for r in prior:
        if not r.get("is_example", False):
            prior_by_bid[r["base_id"]].append(r)

    for base_id, variants in groups.items():
        if base_id_filter and base_id != base_id_filter:
            continue
        en = next(v for v in variants if v["question_language"] == "en")
        print("\n" + "=" * 72)
        print(f"ENGLISH REVIEW | {base_id} | Doc: {en['doc_id']} | Pages: {en['evidence_pages']} | Answerable: {en['answerable']}")
        print(f"Question   : {en['question']}")
        print(f"Gold Answer: {en['gold_answer']}")
        print(f"Evidence   : {en['evidence_text'] or 'N/A (unanswerable)'}")
        if prior_by_bid[base_id]:
            print(f"Prior reviews: {[(r['reviewer_id'], r['decision']) for r in prior_by_bid[base_id]]}")

        action = input("Review this item? [y/skip/quit]: ").strip().lower()
        if action == "quit":
            break
        if action != "y":
            continue

        assessments = {
            dim: _prompt_choice(dim, VALID_ASSESSMENT_VALUES)
            for dim in ENGLISH_DIMENSIONS
        }
        decision = _prompt_choice("overall_decision", VALID_DECISIONS)
        comments = input("  Comments: ").strip()
        append_review_record(
            EN_REVIEWS_PATH, base_id, "en", reviewer_id, assessments, decision, comments
        )
        print(f"  Saved to {EN_REVIEWS_PATH}")


def run_multilingual_review(
    groups: dict[str, list[dict[str, Any]]],
    lang: str,
    reviewer_id: str,
    base_id_filter: str | None = None,
) -> None:
    prior = load_jsonl(MULTI_REVIEWS_PATH)
    prior_by_qid = defaultdict(list)
    for r in prior:
        if not r.get("is_example", False):
            prior_by_qid[r["question_id"]].append(r)

    for base_id, variants in groups.items():
        if base_id_filter and base_id != base_id_filter:
            continue
        en = next(v for v in variants if v["question_language"] == "en")
        tr = next(v for v in variants if v["question_language"] == lang)
        qid = tr["question_id"]

        print("\n" + "=" * 72)
        print(f"MULTILINGUAL REVIEW ({lang}) | {qid} | Doc: {en['doc_id']} | Pages: {en['evidence_pages']}")
        if tr.get("translation_re_review_required"):
            print("  [FLAGGED: translation_re_review_required=True]")
        print(f"English Q   : {en['question']}")
        print(f"Translated Q: {tr['question']}")
        print(f"Gold Answer : {en['gold_answer']}")
        print(f"Evidence    : {en['evidence_text'] or 'N/A (unanswerable)'}")
        if prior_by_qid[qid]:
            print(f"Prior reviews: {[(r['reviewer_id'], r['decision']) for r in prior_by_qid[qid]]}")

        action = input("Review this item? [y/skip/quit]: ").strip().lower()
        if action == "quit":
            break
        if action != "y":
            continue

        assessments = {
            dim: _prompt_choice(dim, VALID_ASSESSMENT_VALUES)
            for dim in MULTILINGUAL_DIMENSIONS
        }
        decision = _prompt_choice("overall_decision", VALID_DECISIONS)
        comments = input("  Comments: ").strip()
        append_review_record(
            MULTI_REVIEWS_PATH, base_id, lang, reviewer_id, assessments, decision, comments
        )
        print(f"  Saved to {MULTI_REVIEWS_PATH}")


def generate_report(questions_path: Path = QUESTIONS_PATH, out_path: Path = STATUS_REPORT_PATH) -> Path:
    questions = load_jsonl(questions_path)
    reviews = load_jsonl(EN_REVIEWS_PATH) + load_jsonl(MULTI_REVIEWS_PATH)
    resolutions = load_jsonl(RESOLUTIONS_PATH)
    summary = summarize_reviews(questions, reviews, resolutions)
    md = format_status_report(summary)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(md, encoding="utf-8")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Dataset human-validation workflow.")
    parser.add_argument(
        "--mode",
        choices=["export-markdown", "review-en", "review-lang", "resolve", "report"],
        default="export-markdown",
    )
    parser.add_argument("--questions", type=Path, default=QUESTIONS_PATH)
    parser.add_argument("--reviewer", default="human_reviewer")
    parser.add_argument("--lang", choices=["hi", "te", "hinglish"], default="hi")
    parser.add_argument("--base-id", default=None)
    args = parser.parse_args()

    groups = load_grouped_questions(args.questions)
    page_records = load_page_records()

    if args.mode == "export-markdown":
        out = export_review_sheet(groups, page_records)
        print(f"Exported review sheet for {len(groups)} base questions -> {out}")
    elif args.mode == "review-en":
        run_english_review(groups, args.reviewer, args.base_id)
    elif args.mode == "review-lang":
        run_multilingual_review(groups, args.lang, args.reviewer, args.base_id)
    elif args.mode == "resolve":
        bid = args.base_id or input("base_id: ").strip()
        lang = input("language [en/hi/te/hinglish]: ").strip()
        final_dec = _prompt_choice("final_decision", VALID_DECISIONS)
        notes = input("resolution_notes: ").strip()
        append_resolution_record(RESOLUTIONS_PATH, bid, lang, args.reviewer, final_dec, notes)
        print(f"Recorded resolution -> {RESOLUTIONS_PATH}")
    elif args.mode == "report":
        out = generate_report(args.questions)
        print(f"Generated human validation status report -> {out}")


if __name__ == "__main__":
    main()
