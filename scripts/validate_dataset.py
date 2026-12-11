"""Validate evaluation JSONL datasets against corpus.yaml and extracted pages."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import yaml

ROOT_DIR = Path(__file__).resolve().parents[1]
CORPUS_YAML = ROOT_DIR / "configs" / "corpus.yaml"
PAGES_JSONL = ROOT_DIR / "data" / "processed" / "quality_checked_pages.jsonl"

ALLOWED_LANGUAGES = {"en", "hi", "te", "hinglish"}
REQUIRED_FIELDS = {
    "question_id",
    "base_id",
    "doc_id",
    "topic",
    "question_language",
    "question",
    "gold_answer",
    "evidence_pages",
    "evidence_text",
    "answerable",
    "review_status",
}


def _normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def load_active_doc_ids(corpus_path: Path = CORPUS_YAML) -> set[str]:
    with open(corpus_path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    return {d["doc_id"] for d in cfg["documents"] if d.get("active", False)}


def load_page_lookup(
    pages_path: Path = PAGES_JSONL,
) -> dict[tuple[str, int], str]:
    lookup: dict[tuple[str, int], str] = {}
    if not pages_path.exists():
        return lookup
    with open(pages_path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rec = json.loads(line)
                lookup[(rec["doc_id"], rec["pdf_page_number"])] = rec.get(
                    "text_cleaned", ""
                )
    return lookup


def validate_records(
    records: list[dict[str, Any]],
    active_doc_ids: set[str],
    page_lookup: dict[tuple[str, int], str] | None = None,
    require_all_languages: bool = True,
) -> list[str]:
    """Return a list of validation error strings (empty if valid)."""
    errors: list[str] = []
    seen_qids: set[str] = set()
    by_base: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for idx, rec in enumerate(records):
        missing = REQUIRED_FIELDS - set(rec.keys())
        if missing:
            errors.append(f"Row {idx}: missing required fields {sorted(missing)}")
            continue

        qid = rec["question_id"]
        if not isinstance(qid, str) or not qid.strip():
            errors.append(f"Row {idx}: invalid question_id {qid!r}")
        elif qid in seen_qids:
            errors.append(f"Duplicate question_id: {qid}")
        else:
            seen_qids.add(qid)

        lang = rec["question_language"]
        if lang not in ALLOWED_LANGUAGES:
            errors.append(f"{qid}: invalid question_language {lang!r}")

        if not isinstance(rec["question"], str) or not rec["question"].strip():
            errors.append(f"{qid}: empty question text")
        if not isinstance(rec["gold_answer"], str) or not rec["gold_answer"].strip():
            errors.append(f"{qid}: empty gold_answer")
        if not isinstance(rec["answerable"], bool):
            errors.append(f"{qid}: answerable must be bool")

        pages = rec["evidence_pages"]
        if not isinstance(pages, list) or not all(isinstance(p, int) and p >= 1 for p in pages):
            errors.append(f"{qid}: evidence_pages must be list of positive ints")
            pages = []

        doc_id = rec["doc_id"]
        if rec["answerable"]:
            if doc_id not in active_doc_ids:
                errors.append(f"{qid}: invalid or inactive doc_id {doc_id!r}")
            if not pages:
                errors.append(f"{qid}: answerable question must have evidence_pages")
            ev_text = rec["evidence_text"]
            if not isinstance(ev_text, str) or not ev_text.strip():
                errors.append(f"{qid}: answerable question must have evidence_text")
            elif page_lookup:
                combined_pages = " ".join(
                    page_lookup.get((doc_id, p), "") for p in pages
                )
                for p in pages:
                    if (doc_id, p) not in page_lookup:
                        errors.append(
                            f"{qid}: evidence page ({doc_id}, {p}) not found in corpus"
                        )
                if _normalize_ws(ev_text) not in _normalize_ws(combined_pages):
                    errors.append(
                        f"{qid}: evidence_text not found verbatim in {doc_id} pages {pages}"
                    )
        else:
            if doc_id is not None and doc_id not in active_doc_ids:
                errors.append(f"{qid}: invalid doc_id {doc_id!r}")
            if pages:
                errors.append(f"{qid}: unanswerable question should have empty evidence_pages")

        by_base[rec["base_id"]].append(rec)

    for base_id, group in by_base.items():
        langs = [r["question_language"] for r in group]
        if len(langs) != len(set(langs)):
            errors.append(f"base_id {base_id}: duplicate language variants {langs}")
        if require_all_languages and set(langs) != ALLOWED_LANGUAGES:
            errors.append(
                f"base_id {base_id}: expected languages {sorted(ALLOWED_LANGUAGES)}, got {sorted(langs)}"
            )
        ref = group[0]
        for r in group[1:]:
            for field in ("doc_id", "topic", "evidence_pages", "answerable"):
                if r[field] != ref[field]:
                    errors.append(
                        f"base_id {base_id}: inconsistent {field} between {ref['question_id']} and {r['question_id']}"
                    )

    return errors


def validate_file(path: Path) -> list[str]:
    records = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    active_docs = load_active_doc_ids()
    page_lookup = load_page_lookup()
    return validate_records(records, active_docs, page_lookup)


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate evaluation JSONL dataset.")
    parser.add_argument(
        "paths",
        nargs="*",
        default=[
            str(ROOT_DIR / "data" / "eval" / "questions.jsonl"),
            str(ROOT_DIR / "data" / "eval" / "pilot_questions.jsonl"),
        ],
        help="JSONL files to validate",
    )
    args = parser.parse_args()

    all_ok = True
    for p_str in args.paths:
        p = Path(p_str)
        if not p.exists():
            print(f"ERROR: File not found: {p}")
            all_ok = False
            continue
        errs = validate_file(p)
        if errs:
            print(f"FAIL {p}: {len(errs)} error(s)")
            for e in errs[:20]:
                print(f"  - {e}")
            all_ok = False
        else:
            count = sum(1 for l in open(p, encoding="utf-8") if l.strip())
            print(f"PASS {p}: {count} records validated cleanly.")

    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
