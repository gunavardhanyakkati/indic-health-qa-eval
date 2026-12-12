"""Frozen Stage 4 evaluation snapshot loading and strict validation."""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)
EXPECTED_LANGUAGES: tuple[str, ...] = ("en", "hi", "te", "hinglish")


@dataclass(frozen=True)
class ValidatedSnapshot:
    """Verified frozen evaluation snapshot for Stage 5."""

    version_id: str
    questions: list[dict[str, Any]]
    all_questions: list[dict[str, Any]]
    manifest: dict[str, Any]
    checksums: dict[str, str]
    corpus_checksum_verified: bool
    n_primary_eval_answerable_clusters: int
    n_primary_eval_unanswerable_clusters: int
    n_excluded_uncertain_clusters: int
    n_identity_en: int
    n_non_english: int


def sha256_file(path: Path) -> str:
    """Compute hex SHA-256 digest of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_and_validate_snapshot(
    snapshot_dir: Path,
    pages_path: Path | None = None,
    expected_corpus_sha256: str | None = None,
    require_corpus_checksum: bool = False,
    expected_version: str = "stage4-v3.1-20261211",
    expected_answerable_clusters: int = 31,
    expected_unanswerable_clusters: int = 5,
    expected_excluded_clusters: int = 14,
) -> ValidatedSnapshot:
    """Load and strictly validate the frozen evaluation snapshot.

    Selects exclusively the answerable `primary_eval` queries (31 base IDs x 4
    languages = 124 rows). Fails immediately on any missing file, checksum
    mismatch, duplicate ID, or count/language invariant violation.
    """
    manifest_path = snapshot_dir / "snapshot_manifest.json"
    questions_path = snapshot_dir / "questions.jsonl"
    elig_path = snapshot_dir / "benchmark_eligibility_manifest.jsonl"

    for p in (manifest_path, questions_path, elig_path):
        if not p.exists():
            raise FileNotFoundError(f"Required snapshot file missing: {p}")

    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)

    version_id = manifest.get("version_id")
    if version_id != expected_version:
        raise ValueError(
            f"Snapshot version mismatch: expected {expected_version!r}, got {version_id!r}"
        )

    checksums = manifest.get("checksums_sha256", {})
    actual_q_sha = sha256_file(questions_path)
    actual_e_sha = sha256_file(elig_path)
    if checksums.get("questions.jsonl") != actual_q_sha:
        raise ValueError(
            f"Checksum mismatch for {questions_path}: "
            f"expected {checksums.get('questions.jsonl')}, got {actual_q_sha}"
        )
    if checksums.get("benchmark_eligibility_manifest.jsonl") != actual_e_sha:
        raise ValueError(
            f"Checksum mismatch for {elig_path}: "
            f"expected {checksums.get('benchmark_eligibility_manifest.jsonl')}, got {actual_e_sha}"
        )

    verified_checksums = {
        "questions.jsonl": actual_q_sha,
        "benchmark_eligibility_manifest.jsonl": actual_e_sha,
    }

    corpus_checksum_verified = False
    if expected_corpus_sha256:
        if pages_path is None or not pages_path.exists():
            raise FileNotFoundError(f"Corpus pages file missing: {pages_path}")
        actual_p_sha = sha256_file(pages_path)
        if actual_p_sha != expected_corpus_sha256:
            raise ValueError(
                f"Corpus checksum mismatch for {pages_path}: "
                f"expected {expected_corpus_sha256}, got {actual_p_sha}"
            )
        verified_checksums["quality_checked_pages.jsonl"] = actual_p_sha
        corpus_checksum_verified = True
    elif require_corpus_checksum:
        raise ValueError(
            "expected_corpus_sha256 is required when require_corpus_checksum=True."
        )
    else:
        logger.warning(
            "Corpus SHA-256 not provided; skipping corpus checksum verification for %s.",
            pages_path,
        )

    all_questions = _load_jsonl(questions_path)
    elig_rows = _load_jsonl(elig_path)

    total_expected_records = (
        expected_answerable_clusters + expected_unanswerable_clusters + expected_excluded_clusters
    ) * len(EXPECTED_LANGUAGES)
    if len(all_questions) != total_expected_records:
        raise ValueError(
            f"Expected {total_expected_records} question rows, got {len(all_questions)}"
        )
    if len(elig_rows) != total_expected_records:
        raise ValueError(
            f"Expected {total_expected_records} eligibility rows, got {len(elig_rows)}"
        )

    q_by_id: dict[str, dict[str, Any]] = {}
    for q in all_questions:
        qid = q.get("question_id")
        if not qid:
            raise ValueError("Question row missing 'question_id'")
        if qid in q_by_id:
            raise ValueError(f"Duplicate question_id in questions.jsonl: {qid!r}")
        q_by_id[qid] = q

    elig_by_id: dict[str, dict[str, Any]] = {}
    for er in elig_rows:
        qid = er.get("question_id")
        if not qid:
            raise ValueError("Eligibility row missing 'question_id'")
        if qid in elig_by_id:
            raise ValueError(
                f"Duplicate question_id in benchmark_eligibility_manifest.jsonl: {qid!r}"
            )
        elig_by_id[qid] = er

    if set(q_by_id.keys()) != set(elig_by_id.keys()):
        raise ValueError("question_id mismatch between questions.jsonl and eligibility manifest")

    # Validate per-row consistency and partition counts
    primary_ans_base: set[str] = set()
    primary_unans_base: set[str] = set()
    excluded_base: set[str] = set()
    seen_base_langs: set[tuple[str, str]] = set()
    selected_questions: list[dict[str, Any]] = []
    lang_counts: dict[str, int] = {lang: 0 for lang in EXPECTED_LANGUAGES}

    for q in all_questions:
        qid = q["question_id"]
        er = elig_by_id[qid]
        if er.get("version_id") != expected_version:
            raise ValueError(
                f"Eligibility row {qid} version_id={er.get('version_id')!r} != {expected_version!r}"
            )
        for field in ("base_id", "question_language", "doc_id", "answerable"):
            if q.get(field) != er.get(field):
                raise ValueError(
                    f"Field {field!r} mismatch for {qid}: {q.get(field)!r} vs {er.get(field)!r}"
                )

        bid = q["base_id"]
        lang = q["question_language"]
        if lang not in EXPECTED_LANGUAGES:
            raise ValueError(f"Unexpected question_language {lang!r} for {qid}")
        if (bid, lang) in seen_base_langs:
            raise ValueError(f"Duplicate (base_id, question_language): ({bid!r}, {lang!r})")
        seen_base_langs.add((bid, lang))

        group = er.get("eligibility_group")
        if group == "primary_eval":
            if q["answerable"]:
                primary_ans_base.add(bid)
                selected_questions.append(q)
                lang_counts[lang] += 1
            else:
                primary_unans_base.add(bid)
        elif group == "excluded_uncertain":
            excluded_base.add(bid)
        else:
            raise ValueError(f"Unknown eligibility_group {group!r} for {qid}")

    if primary_ans_base & primary_unans_base:
        raise ValueError("Base ID appears as both answerable and unanswerable in primary_eval")
    if (primary_ans_base | primary_unans_base) & excluded_base:
        raise ValueError("Base ID appears in both primary_eval and excluded_uncertain")

    if len(primary_ans_base) != expected_answerable_clusters:
        raise ValueError(
            f"Expected {expected_answerable_clusters} answerable primary_eval base IDs, "
            f"got {len(primary_ans_base)}"
        )
    if len(primary_unans_base) != expected_unanswerable_clusters:
        raise ValueError(
            f"Expected {expected_unanswerable_clusters} unanswerable primary_eval base IDs, "
            f"got {len(primary_unans_base)}"
        )
    if len(excluded_base) != expected_excluded_clusters:
        raise ValueError(
            f"Expected {expected_excluded_clusters} excluded_uncertain base IDs, "
            f"got {len(excluded_base)}"
        )

    expected_selected = expected_answerable_clusters * len(EXPECTED_LANGUAGES)
    if len(selected_questions) != expected_selected:
        raise ValueError(
            f"Expected {expected_selected} answerable primary_eval rows, got {len(selected_questions)}"
        )
    for lang in EXPECTED_LANGUAGES:
        if lang_counts[lang] != expected_answerable_clusters:
            raise ValueError(
                f"Expected {expected_answerable_clusters} rows for language {lang!r}, "
                f"got {lang_counts[lang]}"
            )

    n_identity_en = lang_counts["en"]
    n_non_english = len(selected_questions) - n_identity_en

    return ValidatedSnapshot(
        version_id=version_id,
        questions=selected_questions,
        all_questions=all_questions,
        manifest=manifest,
        checksums=verified_checksums,
        corpus_checksum_verified=corpus_checksum_verified,
        n_primary_eval_answerable_clusters=len(primary_ans_base),
        n_primary_eval_unanswerable_clusters=len(primary_unans_base),
        n_excluded_uncertain_clusters=len(excluded_base),
        n_identity_en=n_identity_en,
        n_non_english=n_non_english,
    )
