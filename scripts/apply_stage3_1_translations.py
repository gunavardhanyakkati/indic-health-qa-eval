"""Apply the 9 Stage 3.1 multilingual translation corrections from multilingual_ai_audit.jsonl.

Modifies ONLY the `question` field of the 9 records classified as `needs_revision`.
Preserves:
  - Backup at data/eval/questions_stage2_pre_translation_fix.jsonl
  - data/eval/reviews/multilingual_ai_audit.jsonl (historical record untouched)
  - All 50 English questions, all gold_answers, all 14 uncertain records, and
    review_status="pending_human_validation" on all 200 records.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
QUESTIONS_PATH = ROOT_DIR / "data" / "eval" / "questions.jsonl"
BACKUP_PATH = ROOT_DIR / "data" / "eval" / "questions_stage2_pre_translation_fix.jsonl"
AUDIT_PATH = ROOT_DIR / "data" / "eval" / "reviews" / "multilingual_ai_audit.jsonl"


def main() -> None:
    if not BACKUP_PATH.exists():
        shutil.copy2(QUESTIONS_PATH, BACKUP_PATH)
        print(f"Backed up questions.jsonl -> {BACKUP_PATH}")

    audit_records = [
        json.loads(l) for l in open(AUDIT_PATH, encoding="utf-8") if l.strip()
    ]
    fixes_by_qid: dict[str, dict[str, Any]] = {
        r["question_id"]: r
        for r in audit_records
        if r["decision"] == "needs_revision"
    }
    assert len(fixes_by_qid) == 9, f"Expected 9 needs_revision items, got {len(fixes_by_qid)}"

    questions = [
        json.loads(l) for l in open(QUESTIONS_PATH, encoding="utf-8") if l.strip()
    ]

    changed: list[str] = []
    for rec in questions:
        qid = rec["question_id"]
        if qid in fixes_by_qid:
            new_q = fixes_by_qid[qid]["proposed_translation"]
            assert new_q, f"Missing proposed_translation for {qid}"
            if rec["question"] != new_q:
                rec["question"] = new_q
                changed.append(qid)

    with open(QUESTIONS_PATH, "w", encoding="utf-8") as f:
        for rec in questions:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print(f"Updated {len(changed)} records: {changed}")


if __name__ == "__main__":
    main()
