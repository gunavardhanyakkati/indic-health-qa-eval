"""Human review workflow for multilingual evaluation dataset.

Displays all 4 language variants grouped by base_id, gold answer, exact
evidence passage, source document ID, page number, and extraction quality
status. Records reviewer decisions to data/eval/review_log.jsonl without
automatically marking any record as validated.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
QUESTIONS_PATH = ROOT_DIR / "data" / "eval" / "questions.jsonl"
PAGES_PATH = ROOT_DIR / "data" / "processed" / "quality_checked_pages.jsonl"
REVIEW_LOG_PATH = ROOT_DIR / "data" / "eval" / "review_log.jsonl"
REVIEW_SHEET_PATH = ROOT_DIR / "data" / "eval" / "review_sheet.md"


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
            f"- **Evidence Passage:** `{ref['evidence_text'] or 'N/A (unanswerable)'}`",
            "",
        ])
        for v in variants:
            lines.append(
                f"  - **`{v['question_language']}`** (`{v.get('translation_status', 'unknown')}`): "
                f"{v['question']}"
            )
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


def interactive_review(
    groups: dict[str, list[dict[str, Any]]],
    page_records: dict[tuple[str, int], dict[str, Any]],
    reviewer: str,
    base_id_filter: str | None = None,
) -> None:
    for base_id, variants in groups.items():
        if base_id_filter and base_id != base_id_filter:
            continue
        ref = variants[0]
        print("=" * 70)
        print(f"BASE ID: {base_id} | Topic: {ref['topic']} | Answerable: {ref['answerable']}")
        print(f"Source: {ref['doc_id']} | Pages: {ref['evidence_pages']} | Status: {ref['review_status']}")
        print(f"Gold Answer: {ref['gold_answer']}")
        print(f"Evidence Text: {ref['evidence_text']}")
        if ref["doc_id"] and ref["evidence_pages"]:
            for p in ref["evidence_pages"]:
                pr = page_records.get((ref["doc_id"], p), {})
                qs = pr.get("quality_metadata", {}).get("quality_status", "unknown")
                print(f"  [Page {p} quality={qs}] {pr.get('text_cleaned', '')[:300]}...")
        for v in variants:
            print(f"  [{v['question_language']}] ({v.get('translation_status')}): {v['question']}")
        status = input("Decision [approved / needs_revision / skip]: ").strip().lower()
        if status in {"approved", "needs_revision"}:
            comments = input("Reviewer comments: ").strip()
            record_review_decision(base_id, reviewer, status, comments)
            print(f"Recorded {status} for {base_id} -> {REVIEW_LOG_PATH}")
        else:
            print("Skipped (remains pending_human_validation).")


def main() -> None:
    parser = argparse.ArgumentParser(description="Dataset human-review workflow.")
    parser.add_argument(
        "--mode",
        choices=["export-markdown", "interactive"],
        default="export-markdown",
    )
    parser.add_argument("--questions", type=Path, default=QUESTIONS_PATH)
    parser.add_argument("--reviewer", default="human_reviewer")
    parser.add_argument("--base-id", default=None)
    args = parser.parse_args()

    groups = load_grouped_questions(args.questions)
    page_records = load_page_records()

    if args.mode == "export-markdown":
        out = export_review_sheet(groups, page_records)
        print(f"Exported review sheet for {len(groups)} base questions -> {out}")
    else:
        interactive_review(groups, page_records, args.reviewer, args.base_id)


if __name__ == "__main__":
    main()
