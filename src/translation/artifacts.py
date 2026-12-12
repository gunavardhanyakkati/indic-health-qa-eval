"""Immutable translation artifact generation, validation, and reuse."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.translation.translator import (
    BaseTranslator,
    TranslationError,
    TranslationResult,
)

REQUIRED_ARTIFACT_FIELDS: tuple[str, ...] = (
    "snapshot_version",
    "question_id",
    "base_id",
    "source_lang",
    "target_lang",
    "source_text",
    "translated_text",
    "status",
    "error",
    "translation_mode",
    "is_identity",
    "is_oracle",
    "cache_hit",
    "provider",
    "model",
    "endpoint",
    "prompt_hash",
    "temperature",
    "prompt_tokens",
    "completion_tokens",
    "total_tokens",
    "usage_missing",
    "estimated_cost_usd",
    "pricing_source",
    "pricing_date",
    "api_latency_ms",
    "cache_lookup_ms",
    "finish_reason",
    "created_utc",
)


@dataclass(frozen=True)
class TranslationArtifactSummary:
    """Summary counts for a generated or loaded translation artifact."""

    artifact_path: Path
    snapshot_version: str
    total_rows: int
    n_identity: int
    n_translated_ok: int
    n_failed: int
    n_cache_hits: int
    failures_report_path: Path | None = None


def _atomic_write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp_f:
            tmp_path = Path(tmp_f.name)
            for row in rows:
                tmp_f.write(json.dumps(row, ensure_ascii=False) + "\n")
            tmp_f.flush()
            os.fsync(tmp_f.fileno())
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def generate_translation_artifact(
    questions: list[dict[str, Any]],
    translator: BaseTranslator,
    output_path: Path,
    snapshot_version: str = "stage4-v3.1-20261211",
    target_lang: str = "en",
    overwrite: bool = False,
) -> TranslationArtifactSummary:
    """Translate each source query once and write an immutable translations.jsonl artifact.

    Never passes gold answers, evidence_pages, or evidence_text to the translator.
    """
    output_path = Path(output_path)
    if output_path.exists() and not overwrite:
        raise FileExistsError(
            f"Immutable translation artifact already exists: {output_path}. "
            "Reuse it with translator='pretranslated_file' or pass overwrite=True."
        )

    rows: list[dict[str, Any]] = []
    n_identity = 0
    n_translated_ok = 0
    n_failed = 0
    n_cache_hits = 0

    endpoint = str(getattr(translator, "base_url", "") or "").strip().rstrip("/").lower()
    temperature = float(getattr(translator, "temperature", 0.0))

    for q in questions:
        qid = q["question_id"]
        bid = q["base_id"]
        src_lang = q["question_language"]
        src_text = q["question"]

        try:
            res = translator.translate(
                src_text,
                source_lang=src_lang,
                target_lang=target_lang,
                base_id=bid,
            )
            if src_lang == target_lang and not res.is_identity:
                raise ValueError(
                    f"English query {qid} was not marked as identity translation."
                )
            if not res.translated_text or not res.translated_text.strip():
                raise TranslationError(f"Empty translation returned for {qid}.")

            if res.is_identity:
                n_identity += 1
            else:
                n_translated_ok += 1
            if res.cache_hit:
                n_cache_hits += 1

            rows.append(
                {
                    "snapshot_version": snapshot_version,
                    "question_id": qid,
                    "base_id": bid,
                    "source_lang": src_lang,
                    "target_lang": target_lang,
                    "source_text": src_text,
                    "translated_text": res.translated_text,
                    "status": "ok",
                    "error": None,
                    "translation_mode": res.translation_mode,
                    "is_identity": res.is_identity,
                    "is_oracle": res.is_oracle,
                    "cache_hit": res.cache_hit,
                    "provider": res.provider,
                    "model": res.model,
                    "endpoint": endpoint,
                    "prompt_hash": res.prompt_hash,
                    "temperature": temperature,
                    "prompt_tokens": res.prompt_tokens,
                    "completion_tokens": res.completion_tokens,
                    "total_tokens": res.total_tokens,
                    "usage_missing": res.usage_missing,
                    "estimated_cost_usd": res.estimated_cost_usd,
                    "pricing_source": res.pricing_source,
                    "pricing_date": res.pricing_date,
                    "api_latency_ms": res.api_latency_ms,
                    "cache_lookup_ms": res.cache_lookup_ms,
                    "finish_reason": res.finish_reason,
                    "created_utc": datetime.now(timezone.utc).isoformat(),
                }
            )
        except TranslationError as exc:
            n_failed += 1
            rows.append(
                {
                    "snapshot_version": snapshot_version,
                    "question_id": qid,
                    "base_id": bid,
                    "source_lang": src_lang,
                    "target_lang": target_lang,
                    "source_text": src_text,
                    "translated_text": None,
                    "status": "failed",
                    "error": str(exc),
                    "translation_mode": "oracle_en" if translator.is_oracle else "real_mt",
                    "is_identity": False,
                    "is_oracle": translator.is_oracle,
                    "cache_hit": False,
                    "provider": translator.provider_name,
                    "model": getattr(translator, "model", ""),
                    "endpoint": endpoint,
                    "prompt_hash": translator.prompt_hash(),
                    "temperature": temperature,
                    "prompt_tokens": None,
                    "completion_tokens": None,
                    "total_tokens": None,
                    "usage_missing": True,
                    "estimated_cost_usd": None,
                    "pricing_source": "",
                    "pricing_date": "",
                    "api_latency_ms": 0.0,
                    "cache_lookup_ms": 0.0,
                    "finish_reason": "error",
                    "created_utc": datetime.now(timezone.utc).isoformat(),
                }
            )

    _atomic_write_jsonl(output_path, rows)
    failures_report_path: Path | None = None
    if n_failed > 0:
        failures_report_path = output_path.with_suffix(".failures.jsonl")
        failed_rows = [r for r in rows if r["status"] == "failed"]
        _atomic_write_jsonl(failures_report_path, failed_rows)

    return TranslationArtifactSummary(
        artifact_path=output_path,
        snapshot_version=snapshot_version,
        total_rows=len(rows),
        n_identity=n_identity,
        n_translated_ok=n_translated_ok,
        n_failed=n_failed,
        n_cache_hits=n_cache_hits,
        failures_report_path=failures_report_path,
    )


def export_translation_failures_report(
    artifact_path: Path,
    report_path: Path,
) -> list[dict[str, Any]]:
    """Extract failed translation rows from an artifact into a separate diagnostic report."""
    artifact_path = Path(artifact_path)
    if not artifact_path.exists():
        raise FileNotFoundError(f"Translation artifact not found: {artifact_path}")
    with open(artifact_path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    failed_rows = [r for r in rows if r.get("status") != "ok"]
    _atomic_write_jsonl(Path(report_path), failed_rows)
    return failed_rows


def load_and_validate_translation_artifact(
    artifact_path: Path,
    expected_questions: list[dict[str, Any]],
    expected_snapshot_version: str = "stage4-v3.1-20261211",
    expected_target_lang: str = "en",
    require_complete: bool = True,
) -> dict[str, dict[str, Any]]:
    """Load and strictly validate a translations.jsonl artifact before reuse."""
    artifact_path = Path(artifact_path)
    if not artifact_path.exists():
        raise FileNotFoundError(f"Translation artifact not found: {artifact_path}")

    with open(artifact_path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]

    if len(rows) != len(expected_questions):
        raise ValueError(
            f"Translation artifact row count mismatch: expected {len(expected_questions)}, got {len(rows)}"
        )

    expected_by_qid = {q["question_id"]: q for q in expected_questions}
    records_by_qid: dict[str, dict[str, Any]] = {}
    failed_qids: list[str] = []
    n_identity = 0
    n_non_en = 0

    for row in rows:
        missing = [k for k in REQUIRED_ARTIFACT_FIELDS if k not in row]
        if missing:
            raise ValueError(
                f"Translation artifact row missing required fields {missing}: {row.get('question_id')}"
            )
        qid = row["question_id"]
        if qid in records_by_qid:
            raise ValueError(f"Duplicate question_id in translation artifact: {qid!r}")
        if qid not in expected_by_qid:
            raise ValueError(f"Unexpected question_id in translation artifact: {qid!r}")

        q = expected_by_qid[qid]
        if row["snapshot_version"] != expected_snapshot_version:
            raise ValueError(
                f"Artifact snapshot_version mismatch for {qid}: "
                f"expected {expected_snapshot_version!r}, got {row['snapshot_version']!r}"
            )
        if row["base_id"] != q["base_id"]:
            raise ValueError(f"Artifact base_id mismatch for {qid}")
        if row["source_lang"] != q["question_language"]:
            raise ValueError(f"Artifact source_lang mismatch for {qid}")
        if row["target_lang"] != expected_target_lang:
            raise ValueError(f"Artifact target_lang mismatch for {qid}")
        if row["source_text"] != q["question"]:
            raise ValueError(f"Artifact source_text mismatch for {qid}")

        if row["source_lang"] == expected_target_lang:
            if not row["is_identity"] or row["translation_mode"] != "identity":
                raise ValueError(f"English row {qid} must be marked as identity translation")
            if row["status"] != "ok" or row["translated_text"] != row["source_text"]:
                raise ValueError(f"English identity row {qid} has invalid translated_text/status")
            n_identity += 1
        else:
            if row["is_identity"]:
                raise ValueError(f"Non-English row {qid} must not be marked is_identity=True")
            n_non_en += 1

        if row["status"] == "ok":
            txt = row["translated_text"]
            if not isinstance(txt, str) or not txt.strip():
                raise ValueError(f"Artifact row {qid} has status='ok' but empty translated_text")
        elif row["status"] == "failed":
            if not row.get("error"):
                raise ValueError(f"Artifact row {qid} has status='failed' without error message")
            failed_qids.append(qid)
        else:
            raise ValueError(f"Unknown artifact status {row['status']!r} for {qid}")

        records_by_qid[qid] = row

    if require_complete and failed_qids:
        raise ValueError(
            f"Incomplete translation artifact {artifact_path}: {len(failed_qids)} failed row(s) "
            f"({failed_qids[:5]}) cannot be accepted for primary retrieval evaluation."
        )

    expected_en = sum(1 for q in expected_questions if q["question_language"] == expected_target_lang)
    expected_non_en = len(expected_questions) - expected_en
    if n_identity != expected_en or n_non_en != expected_non_en:
        raise ValueError(
            f"Artifact language split mismatch: expected {expected_en} identity and "
            f"{expected_non_en} non-English, got {n_identity} and {n_non_en}"
        )

    return records_by_qid


class PretranslatedArtifactTranslator(BaseTranslator):
    """Read-only translator backed by a validated translations.jsonl artifact."""

    provider_name = "pretranslated_artifact"
    is_oracle = False

    def __init__(
        self,
        artifact_path: Path,
        expected_questions: list[dict[str, Any]],
        expected_snapshot_version: str = "stage4-v3.1-20261211",
        expected_target_lang: str = "en",
        require_complete: bool = True,
    ) -> None:
        self.artifact_path = Path(artifact_path)
        self._records_by_qid = load_and_validate_translation_artifact(
            artifact_path=self.artifact_path,
            expected_questions=expected_questions,
            expected_snapshot_version=expected_snapshot_version,
            expected_target_lang=expected_target_lang,
            require_complete=require_complete,
        )
        # Build lookup by (source_lang, target_lang, source_text, base_id) and question_id
        self._by_key: dict[tuple[str, str, str, str | None], dict[str, Any]] = {}
        oracle_flags = set()
        models = set()
        providers = set()
        for r in self._records_by_qid.values():
            self._by_key[(r["source_lang"], r["target_lang"], r["source_text"], r["base_id"])] = r
            oracle_flags.add(bool(r["is_oracle"]))
            if r["model"]:
                models.add(r["model"])
            if r["provider"]:
                providers.add(r["provider"])

        self.is_oracle = bool(oracle_flags == {True})
        self.model = next(iter(models)) if len(models) == 1 else ""
        if len(providers) == 1:
            self.provider_name = next(iter(providers))

    def get_record(self, question_id: str) -> dict[str, Any]:
        return self._records_by_qid[question_id]

    def translate_question(self, question: dict[str, Any], target_lang: str = "en") -> TranslationResult:
        qid = question["question_id"]
        if qid not in self._records_by_qid:
            raise KeyError(f"question_id {qid!r} not found in {self.artifact_path}")
        return self._record_to_result(self._records_by_qid[qid])

    def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str = "en",
        base_id: str | None = None,
    ) -> TranslationResult:
        rec = self._by_key.get((source_lang, target_lang, text, base_id))
        if rec is None:
            raise KeyError(
                f"No pretranslated record for ({source_lang!r}, {target_lang!r}, base_id={base_id!r})"
            )
        return self._record_to_result(rec)

    @staticmethod
    def _record_to_result(rec: dict[str, Any]) -> TranslationResult:
        if rec["status"] == "failed":
            raise TranslationError(rec.get("error") or f"Translation failed for {rec['question_id']}")
        return TranslationResult(
            source_text=rec["source_text"],
            translated_text=rec["translated_text"],
            source_lang=rec["source_lang"],
            target_lang=rec["target_lang"],
            provider=rec["provider"],
            translation_mode=rec["translation_mode"],
            is_identity=bool(rec["is_identity"]),
            is_oracle=bool(rec["is_oracle"]),
            model=rec["model"],
            prompt_hash=rec["prompt_hash"],
            prompt_tokens=rec["prompt_tokens"],
            completion_tokens=rec["completion_tokens"],
            total_tokens=rec["total_tokens"],
            usage_missing=bool(rec["usage_missing"]),
            latency_ms=float(rec["cache_lookup_ms"]),
            api_latency_ms=float(rec["api_latency_ms"]),
            cache_lookup_ms=float(rec["cache_lookup_ms"]),
            estimated_cost_usd=rec["estimated_cost_usd"],
            pricing_source=rec["pricing_source"],
            pricing_date=rec["pricing_date"],
            finish_reason=rec["finish_reason"],
            cache_hit=bool(rec["cache_hit"]),
        )
