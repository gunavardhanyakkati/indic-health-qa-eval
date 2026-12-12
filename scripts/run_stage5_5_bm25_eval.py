"""Stage 5.5 — CPU BM25 retrieval evaluation (Native, Real MT, Oracle EN) with Stage 4 parity gate."""

from __future__ import annotations

import csv
import importlib.metadata
import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.chunking import ChunkConfig, chunk_corpus, load_pages
from src.evaluation.metrics import is_chunk_relevant, score_query_results
from src.evaluation.snapshot import load_and_validate_snapshot, sha256_file
from src.retrieval.bm25 import BM25Retriever
from src.translation.artifacts import PretranslatedArtifactTranslator
from src.translation.translator import OracleEnglishTranslator

SNAPSHOT_DIR = ROOT_DIR / "data" / "eval" / "snapshots" / "stage4-v3.1-20261211"
PAGES_PATH = ROOT_DIR / "data" / "processed" / "quality_checked_pages.jsonl"
CORPUS_SHA256 = "067a0813cbdc5195b869fac555a184238b7cee82c137f144ea94625b90517036"
TRANSLATIONS_PATH = ROOT_DIR / "experiments" / "results_v4_stage5" / "translations_indictrans2_v1.jsonl"
AUDIT_PATH = ROOT_DIR / "experiments" / "results_v4_stage5" / "translation_quality_review_final_93.jsonl"
STAGE4_BM25_CSV = ROOT_DIR / "experiments" / "results_v3" / "validation" / "final_metric_audit" / "bm25_per_query_results.csv"
OUT_DIR = ROOT_DIR / "experiments" / "results_v4_stage5" / "retrieval_eval"

PARITY_TOL = 1e-12
METRICS = ("recall_at_5", "recall_at_10", "mrr", "ndcg_at_10")


def verify_stage4_parity(
    native_rows: list[dict[str, Any]],
    stage4_csv: Path,
    tol: float = PARITY_TOL,
) -> float:
    """Verify exact metric parity (<= 1e-12) against Stage 4 per-query CSV."""
    if not stage4_csv.exists():
        raise FileNotFoundError(f"Stage 4 reference CSV missing: {stage4_csv}")
    with open(stage4_csv, encoding="utf-8", newline="") as f:
        ref_by_qid = {r["query_id"]: r for r in csv.DictReader(f)}

    if len(native_rows) != len(ref_by_qid):
        raise ValueError(
            f"Stage 4 parity row count mismatch: {len(native_rows)} vs {len(ref_by_qid)}"
        )

    max_delta = 0.0
    for row in native_rows:
        qid = row["query_id"]
        if qid not in ref_by_qid:
            raise ValueError(f"Stage 4 parity missing query_id: {qid}")
        ref = ref_by_qid[qid]
        for m in METRICS:
            delta = abs(float(row[m]) - float(ref[m]))
            if delta > max_delta:
                max_delta = delta
            if delta > tol:
                raise ValueError(
                    f"Stage 4 parity failed for ({qid}, {m}): "
                    f"got {row[m]}, expected {ref[m]} (delta={delta:.3e} > {tol:.1e})"
                )
    return max_delta


def main() -> int:
    snap = load_and_validate_snapshot(
        snapshot_dir=SNAPSHOT_DIR,
        pages_path=PAGES_PATH,
        expected_corpus_sha256=CORPUS_SHA256,
        require_corpus_checksum=True,
    )
    pages = load_pages(PAGES_PATH)
    chunks = chunk_corpus(
        pages, ChunkConfig(strategy="fixed_token", chunk_size=512, overlap=64)
    )
    if len(chunks) != 529:
        raise ValueError(f"Expected 529 fixed_token chunks, got {len(chunks)}")

    mt_translator = PretranslatedArtifactTranslator(
        artifact_path=TRANSLATIONS_PATH,
        expected_questions=snap.questions,
        expected_snapshot_version=snap.version_id,
        require_complete=True,
    )
    oracle_translator = OracleEnglishTranslator(snap.questions)
    retriever = BM25Retriever(chunks)

    rel_count_by_base: dict[str, int] = {}
    for q in snap.questions:
        bid = q["base_id"]
        if bid not in rel_count_by_base:
            rel_count_by_base[bid] = sum(1 for c in chunks if is_chunk_relevant(c, q))

    all_rows: list[dict[str, Any]] = []
    native_rows: list[dict[str, Any]] = []

    conditions = [
        ("bm25_native", "native"),
        ("bm25_mt", "mt"),
        ("bm25_oracle", "oracle"),
    ]

    for system_id, cond in conditions:
        for q in snap.questions:
            if cond == "native":
                query_text = q["question"]
                is_oracle = False
                is_identity = False
            elif cond == "mt":
                tr = mt_translator.translate_question(q, target_lang="en")
                query_text = tr.translated_text
                is_oracle = False
                is_identity = tr.is_identity
            else:
                tr = oracle_translator.translate(
                    q["question"],
                    source_lang=q["question_language"],
                    target_lang="en",
                    base_id=q["base_id"],
                )
                query_text = tr.translated_text
                is_oracle = tr.is_oracle
                is_identity = tr.is_identity

            t0 = time.perf_counter()
            hits = retriever.retrieve(query_text, top_k=10)
            ret_ms = (time.perf_counter() - t0) * 1000.0
            scored = score_query_results(
                q, hits, latency_ms=ret_ms, total_relevant=rel_count_by_base[q["base_id"]]
            )
            out_row = {
                "system_id": system_id,
                "retriever": "bm25",
                "condition": cond,
                "query_id": q["question_id"],
                "base_id": q["base_id"],
                "lang": q["question_language"],
                "is_oracle": is_oracle,
                "is_identity": is_identity,
                "recall_at_5": scored["recall_at_5"],
                "recall_at_10": scored["recall_at_10"],
                "mrr": scored["mrr"],
                "ndcg_at_10": scored["ndcg_at_10"],
                "retrieval_latency_ms": round(ret_ms, 4),
            }
            all_rows.append(out_row)
            if cond == "native":
                native_rows.append(out_row)

    max_parity_delta = verify_stage4_parity(native_rows, STAGE4_BM25_CSV, tol=PARITY_TOL)
    print(f"Stage 4 BM25 parity PASSED: max_abs_delta = {max_parity_delta:.3e} <= {PARITY_TOL:.1e}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_csv = OUT_DIR / "stage5_bm25_per_query.csv"
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)

    manifest = {
        "evaluated_utc": datetime.now(timezone.utc).isoformat(),
        "snapshot_version": snap.version_id,
        "checksums_sha256": {
            **snap.checksums,
            "translations_indictrans2_v1.jsonl": sha256_file(TRANSLATIONS_PATH),
            "translation_quality_review_final_93.jsonl": sha256_file(AUDIT_PATH),
            "stage5_bm25_per_query.csv": sha256_file(out_csv),
        },
        "retrieval_config": {
            "retriever": "BM25Retriever",
            "chunking_strategy": "fixed_token",
            "chunk_size": 512,
            "overlap": 64,
            "n_chunks": len(chunks),
            "top_k": 10,
        },
        "stage4_parity": {
            "reference_csv": str(STAGE4_BM25_CSV),
            "max_abs_delta": max_parity_delta,
            "tolerance": PARITY_TOL,
            "passed": True,
        },
        "population_base_ids": sorted({q["base_id"] for q in snap.questions}),
        "n_rows_exported": len(all_rows),
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "rank_bm25": importlib.metadata.version("rank_bm25"),
        },
    }
    (OUT_DIR / "stage5_bm25_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Wrote {len(all_rows)} BM25 rows to {out_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
