"""Stage 5.3 — Generate the frozen Stage 5 real MT translation artifact."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.evaluation.snapshot import load_and_validate_snapshot, sha256_file
from src.translation.artifacts import (
    generate_translation_artifact,
    load_and_validate_translation_artifact,
)
from src.translation.translator import (
    MODEL_PRICING_REGISTRY,
    CachedTranslator,
    OpenAICompatibleTranslator,
)


def _resolve_path(val: str | Path) -> Path:
    p = Path(val)
    return p if p.is_absolute() else ROOT_DIR / p


def _latency_stats(values: list[float]) -> dict[str, float]:
    if not values:
        return {"count": 0, "mean_ms": 0.0, "median_ms": 0.0, "p95_ms": 0.0, "min_ms": 0.0, "max_ms": 0.0}
    arr = np.asarray(values, dtype=np.float64)
    return {
        "count": int(arr.size),
        "mean_ms": round(float(np.mean(arr)), 3),
        "median_ms": round(float(np.median(arr)), 3),
        "p95_ms": round(float(np.percentile(arr, 95)), 3),
        "min_ms": round(float(np.min(arr)), 3),
        "max_ms": round(float(np.max(arr)), 3),
    }


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Stage 5.3 Real MT Artifact Generator")
    parser.add_argument(
        "--config",
        type=Path,
        default=ROOT_DIR / "configs" / "experiments_stage5.yaml",
    )
    args = parser.parse_args()

    with open(args.config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    # 1. Validate frozen snapshot and corpus checksum
    snap = load_and_validate_snapshot(
        snapshot_dir=_resolve_path(cfg["snapshot_dir"]),
        pages_path=_resolve_path(cfg["pages_path"]),
        expected_corpus_sha256=cfg.get("corpus_sha256"),
        require_corpus_checksum=bool(cfg.get("require_corpus_checksum", True)),
        expected_version=str(cfg.get("snapshot_version", "stage4-v3.1-20261211")),
        expected_answerable_clusters=int(cfg.get("expected_clusters", 31)),
        expected_unanswerable_clusters=int(cfg.get("expected_unanswerable_clusters", 5)),
        expected_excluded_clusters=int(cfg.get("expected_excluded_clusters", 14)),
    )

    if len(snap.questions) != 124 or snap.n_identity_en != 31 or snap.n_non_english != 93:
        raise ValueError(
            f"Unexpected snapshot counts: total={len(snap.questions)}, "
            f"en={snap.n_identity_en}, non_en={snap.n_non_english}"
        )

    td = cfg["translation_defaults"]
    output_path = _resolve_path(td["translations_path"])
    if output_path.exists():
        raise FileExistsError(
            f"Output artifact already exists: {output_path}. Will not overwrite."
        )

    model = str(td["model"])
    pricing = MODEL_PRICING_REGISTRY.get(model)
    if pricing is None:
        raise ValueError(f"Model {model!r} has no verified pricing entry in MODEL_PRICING_REGISTRY.")

    has_key = bool(os.getenv("TRANSLATION_API_KEY") or os.getenv("LLM_API_KEY"))
    if not has_key:
        raise RuntimeError("Missing TRANSLATION_API_KEY or LLM_API_KEY in environment/.env.")

    base_url = (os.getenv("LLM_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
    est_cost_usd = (
        snap.n_non_english
        * (85.0 * pricing.input_per_1m_usd + 25.0 * pricing.output_per_1m_usd)
        / 1_000_000.0
    )

    print("=== STAGE 5.3 PRECONDITIONS VERIFIED ===")
    print(f"Snapshot: {snap.version_id} ({len(snap.questions)} queries: {snap.n_identity_en} en, {snap.n_non_english} non-en)")
    print(f"Corpus SHA-256 verified: {snap.corpus_checksum_verified} ({snap.checksums.get('quality_checked_pages.jsonl')})")
    print(f"Model: {model} | Endpoint: {base_url}")
    print(f"Pricing: ${pricing.input_per_1m_usd}/1M in, ${pricing.output_per_1m_usd}/1M out ({pricing.source}, {pricing.verified_date})")
    print(f"Estimated cost (93 queries @ ~85 in / ~25 out tokens): ${est_cost_usd:.6f} USD")
    print(f"Output artifact: {output_path}")

    inner = OpenAICompatibleTranslator(
        base_url=base_url,
        model=model,
        temperature=float(td.get("temperature", 0.0)),
        timeout_s=float(td.get("timeout_s", 30.0)),
        max_retries=int(td.get("max_retries", 3)),
        language_labels=td.get("language_labels"),
        pricing=pricing,
    )
    cache_path = _resolve_path(td.get("cache_path", "data/processed/stage5_translation_cache.json"))
    cached = CachedTranslator(inner=inner, cache_path=cache_path)

    art_summary = generate_translation_artifact(
        questions=snap.questions,
        translator=cached,
        output_path=output_path,
        snapshot_version=snap.version_id,
        target_lang="en",
        overwrite=False,
    )

    with open(output_path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]

    non_en_rows = [r for r in rows if not r["is_identity"]]
    ok_non_en = [r for r in non_en_rows if r["status"] == "ok"]
    api_calls = [r for r in non_en_rows if r["status"] == "ok" and not r["cache_hit"]]
    cache_hits = [r for r in non_en_rows if r["cache_hit"]]

    prompt_tokens = sum(int(r["prompt_tokens"] or 0) for r in ok_non_en)
    completion_tokens = sum(int(r["completion_tokens"] or 0) for r in ok_non_en)
    total_tokens = sum(int(r["total_tokens"] or 0) for r in ok_non_en)
    usage_missing_count = sum(1 for r in ok_non_en if r.get("usage_missing"))
    known_cost = sum(float(r["estimated_cost_usd"]) for r in ok_non_en if r["estimated_cost_usd"] is not None)
    unknown_cost_count = sum(1 for r in ok_non_en if r["estimated_cost_usd"] is None)

    is_complete = False
    validation_error: str | None = None
    try:
        load_and_validate_translation_artifact(
            artifact_path=output_path,
            expected_questions=snap.questions,
            expected_snapshot_version=snap.version_id,
            require_complete=True,
        )
        is_complete = True
    except ValueError as exc:
        validation_error = str(exc)

    metadata: dict[str, Any] = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "snapshot_version": snap.version_id,
        "checksums_sha256": {
            **snap.checksums,
            "translations_artifact": sha256_file(output_path),
        },
        "config_snapshot": {
            "model": model,
            "endpoint": base_url,
            "temperature": float(td.get("temperature", 0.0)),
            "timeout_s": float(td.get("timeout_s", 30.0)),
            "max_retries": int(td.get("max_retries", 3)),
            "prompt_hash": inner.prompt_hash(),
            "language_labels": inner.language_labels,
            "pricing": {
                "input_per_1m_usd": pricing.input_per_1m_usd,
                "output_per_1m_usd": pricing.output_per_1m_usd,
                "source": pricing.source,
                "verified_date": pricing.verified_date,
            },
            "cache_path": str(td.get("cache_path")),
            "translations_path": str(td["translations_path"]),
        },
        "summary": {
            "artifact_complete": is_complete,
            "validation_error": validation_error,
            "total_rows": art_summary.total_rows,
            "successful_translations": art_summary.n_translated_ok,
            "failed_translations": art_summary.n_failed,
            "identity_rows": art_summary.n_identity,
            "api_requests": len(api_calls),
            "cache_hits": len(cache_hits),
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "usage_missing_count": usage_missing_count,
            "estimated_cost_usd": round(known_cost, 8) if unknown_cost_count == 0 else None,
            "known_cost_usd": round(known_cost, 8),
            "unknown_cost_count": unknown_cost_count,
            "api_latency_stats": _latency_stats([float(r["api_latency_ms"]) for r in ok_non_en]),
            "cache_lookup_latency_stats": _latency_stats([float(r["cache_lookup_ms"]) for r in cache_hits]),
            "failures_report_path": str(art_summary.failures_report_path) if art_summary.failures_report_path else None,
        },
    }

    meta_path = output_path.with_name("translation_run_metadata.json")
    meta_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n=== STAGE 5.3 TRANSLATION SUMMARY ===")
    print(json.dumps(metadata["summary"], indent=2))
    print(f"Metadata written to: {meta_path}")
    return 0 if is_complete else 1


if __name__ == "__main__":
    raise SystemExit(main())
