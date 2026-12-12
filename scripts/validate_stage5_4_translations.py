"""Stage 5.4 — Validate 124-row translation artifact and generate review & integrity reports."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.evaluation.snapshot import load_and_validate_snapshot, sha256_file
from src.translation.artifacts import (
    export_translation_failures_report,
    load_and_validate_translation_artifact,
)

# Preserved pilot quality assessments (Stage 5.3B.5 and 5.3C)
PILOT_RATINGS: dict[str, tuple[str, str]] = {
    "DRTB-005-hinglish": ("PASS", "Pilot 5.3B.5"),
    "DRTB-006-hinglish": ("PASS", "Pilot 5.3B.5"),
    "DRTB-007-hinglish": ("FAIL", "Pilot 5.3B.5: lost CBC monitoring frequency"),
    "IMM-003-hinglish": ("PASS", "Pilot 5.3B.5"),
    "IMM-011-hinglish": ("PASS", "Pilot 5.3B.5"),
    "IMM-014-hinglish": ("PASS", "Pilot 5.3B.5"),
    "IMM-015-hinglish": ("PASS", "Pilot 5.3B.5"),
    "WHOA-003-hinglish": ("PASS", "Pilot 5.3B.5"),
    "WHOT-001-hinglish": ("PASS", "Pilot 5.3B.5"),
    "WHOT-004-hinglish": ("MINOR", "Pilot 5.3B.5"),
    "DRTB-005-hi": ("PASS", "Pilot 5.3C"),
    "DRTB-006-hi": ("PASS", "Pilot 5.3C"),
    "DRTB-007-hi": ("MINOR", "Pilot 5.3C: lost explicit frequency wording"),
    "IMM-003-hi": ("PASS", "Pilot 5.3C"),
    "IMM-011-hi": ("PASS", "Pilot 5.3C"),
    "IMM-014-hi": ("PASS", "Pilot 5.3C"),
    "IMM-015-hi": ("PASS", "Pilot 5.3C"),
    "WHOA-003-hi": ("PASS", "Pilot 5.3C"),
    "WHOT-001-hi": ("PASS", "Pilot 5.3C"),
    "WHOT-004-hi": ("PASS", "Pilot 5.3C"),
    "DRTB-005-te": ("PASS", "Pilot 5.3C"),
    "DRTB-006-te": ("PASS", "Pilot 5.3C"),
    "DRTB-007-te": ("PASS", "Pilot 5.3C"),
    "IMM-003-te": ("PASS", "Pilot 5.3C"),
    "IMM-011-te": ("FAIL", "Pilot 5.3C: serious translated as severe"),
    "IMM-014-te": ("PASS", "Pilot 5.3C"),
    "IMM-015-te": ("PASS", "Pilot 5.3C"),
    "WHOA-003-te": ("FAIL", "Pilot 5.3C: altered 'vitamins other than iron'"),
    "WHOT-001-te": ("PASS", "Pilot 5.3C"),
    "WHOT-004-te": ("PASS", "Pilot 5.3C"),
}


def validate_and_generate_reports(
    artifact_path: Path,
    snapshot_dir: Path,
    output_dir: Path,
    pages_path: Path | None = None,
    expected_corpus_sha256: str | None = None,
) -> dict[str, Any]:
    snap = load_and_validate_snapshot(
        snapshot_dir=snapshot_dir,
        pages_path=pages_path,
        expected_corpus_sha256=expected_corpus_sha256,
        require_corpus_checksum=bool(expected_corpus_sha256),
    )

    # Load allowing failures first so we can inspect & report both completeness and failures
    records_by_qid = load_and_validate_translation_artifact(
        artifact_path=artifact_path,
        expected_questions=snap.questions,
        expected_snapshot_version=snap.version_id,
        require_complete=False,
    )

    base_ids_by_lang: dict[str, set[str]] = defaultdict(set)
    for r in records_by_qid.values():
        base_ids_by_lang[r["source_lang"]].add(r["base_id"])

    expected_base_set = {q["base_id"] for q in snap.questions}
    for lang in ("en", "hi", "te", "hinglish"):
        if base_ids_by_lang[lang] != expected_base_set:
            raise ValueError(f"base_id set mismatch for language {lang!r}")

    output_dir.mkdir(parents=True, exist_ok=True)
    failures_path = output_dir / "execution_failures_report.jsonl"
    failed_rows = export_translation_failures_report(artifact_path, failures_path)

    en_refs = {q["base_id"]: q["question"] for q in snap.questions if q["question_language"] == "en"}

    # Generate 93-row quality review markdown table
    review_lines = [
        "# Stage 5.4 — 93-Query Translation Quality Review",
        "",
        "English reference is shown strictly for post-hoc semantic assessment (never passed to the model).",
        "",
        "| `question_id` | Lang | Status | Rating | Original Question | Translated English | English Reference | Notes |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    rating_counts: dict[str, dict[str, int]] = {
        lang: {"PASS": 0, "MINOR": 0, "FAIL": 0, "PENDING_REVIEW": 0, "EXEC_FAILED": 0}
        for lang in ("hi", "te", "hinglish")
    }

    for q in snap.questions:
        if q["question_language"] == "en":
            continue
        qid = q["question_id"]
        lang = q["question_language"]
        rec = records_by_qid[qid]
        if rec["status"] != "ok":
            rating = "EXEC_FAILED"
            note = rec.get("error") or "Execution failure"
            trans = ""
        else:
            rating, note = PILOT_RATINGS.get(qid, ("PENDING_REVIEW", ""))
            trans = rec["translated_text"] or ""
        rating_counts[lang][rating] += 1
        orig = rec["source_text"].replace("|", "\\|")
        trans_s = trans.replace("|", "\\|")
        ref_s = en_refs[q["base_id"]].replace("|", "\\|")
        note_s = note.replace("|", "\\|")
        review_lines.append(
            f"| `{qid}` | `{lang}` | `{rec['status']}` | `{rating}` | {orig} | {trans_s} | {ref_s} | {note_s} |"
        )

    review_md_path = output_dir / "translation_quality_review_93.md"
    review_md_path.write_text("\n".join(review_lines) + "\n", encoding="utf-8")

    integrity = {
        "snapshot_version": snap.version_id,
        "artifact_path": str(artifact_path),
        "artifact_sha256": sha256_file(artifact_path),
        "snapshot_checksums": snap.checksums,
        "corpus_checksum_verified": snap.corpus_checksum_verified,
        "total_rows": len(records_by_qid),
        "rows_per_language": {lang: len(base_ids_by_lang[lang]) for lang in ("en", "hi", "te", "hinglish")},
        "unique_base_ids": len(expected_base_set),
        "execution_failures_count": len(failed_rows),
        "execution_failures_report": str(failures_path),
        "complete_for_primary_eval": len(failed_rows) == 0,
        "quality_summary_by_language": rating_counts,
        "review_table_path": str(review_md_path),
    }

    integrity_path = output_dir / "artifact_integrity_report.json"
    integrity_path.write_text(json.dumps(integrity, indent=2, ensure_ascii=False), encoding="utf-8")
    return integrity


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Stage 5.4 translation artifact.")
    parser.add_argument(
        "--artifact",
        type=Path,
        default=ROOT_DIR / "experiments" / "results_v4_stage5" / "translations_indictrans2_v1.jsonl",
    )
    parser.add_argument(
        "--snapshot-dir",
        type=Path,
        default=ROOT_DIR / "data" / "eval" / "snapshots" / "stage4-v3.1-20261211",
    )
    parser.add_argument(
        "--pages-path",
        type=Path,
        default=ROOT_DIR / "data" / "processed" / "quality_checked_pages.jsonl",
    )
    parser.add_argument(
        "--corpus-sha256",
        default="067a0813cbdc5195b869fac555a184238b7cee82c137f144ea94625b90517036",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT_DIR / "experiments" / "results_v4_stage5",
    )
    args = parser.parse_args()

    if not args.artifact.exists():
        print(
            f"Translation artifact not found: {args.artifact}. "
            "Run notebooks/stage5_4_full_translation.ipynb on Colab GPU first.",
            file=sys.stderr,
        )
        return 2

    report = validate_and_generate_reports(
        artifact_path=args.artifact,
        snapshot_dir=args.snapshot_dir,
        output_dir=args.output_dir,
        pages_path=args.pages_path,
        expected_corpus_sha256=args.corpus_sha256,
    )
    print(json.dumps(report, indent=2))
    return 0 if report["complete_for_primary_eval"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
