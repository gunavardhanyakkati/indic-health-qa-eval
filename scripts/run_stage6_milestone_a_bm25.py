"""Stage 6 Milestone A (Local CPU): Materialize BM25 top-10 contexts and verify Stage 5 parity.

Preserves frozen Stage 4/5 artifacts untouched and writes outputs exclusively under
experiments/results_v5_stage6/retrieval_contexts/.
"""

from __future__ import annotations

import argparse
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
STAGE5_TRANSLATIONS_PATH = (
    ROOT_DIR / "experiments" / "results_v4_stage5" / "translations_indictrans2_v1.jsonl"
)
STAGE5_BM25_CSV = (
    ROOT_DIR
    / "experiments"
    / "results_v4_stage5"
    / "retrieval_eval"
    / "stage5_bm25_per_query.csv"
)
OUT_DIR = ROOT_DIR / "experiments" / "results_v5_stage6" / "retrieval_contexts"
UNA_TRANSLATIONS_PATH = OUT_DIR / "una_translations_indictrans2_v1.jsonl"

PARITY_TOL = 1e-12
METRICS = ("recall_at_5", "recall_at_10", "mrr", "ndcg_at_10")


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_primary_144_questions(
    snapshot_dir: Path,
    all_questions: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Return all 144 primary_eval queries (124 answerable + 20 unanswerable)."""
    elig_rows = _load_jsonl(snapshot_dir / "benchmark_eligibility_manifest.jsonl")
    primary_qids = {
        r["question_id"] for r in elig_rows if r.get("eligibility_group") == "primary_eval"
    }
    primary = [q for q in all_questions if q["question_id"] in primary_qids]
    if len(primary) != 144:
        raise ValueError(f"Expected 144 primary_eval questions, got {len(primary)}")
    return primary


def verify_stage5_parity(
    computed_rows: list[dict[str, Any]],
    stage5_csv: Path,
    tol: float = PARITY_TOL,
) -> float:
    """Verify exact metric parity (<= 1e-12) against frozen Stage 5 per-query CSV."""
    if not stage5_csv.exists():
        raise FileNotFoundError(f"Stage 5 reference CSV missing: {stage5_csv}")
    with open(stage5_csv, encoding="utf-8", newline="") as f:
        ref_by_key = {(r["system_id"], r["query_id"]): r for r in csv.DictReader(f)}

    if len(computed_rows) != len(ref_by_key):
        raise ValueError(
            f"Stage 5 parity row count mismatch: {len(computed_rows)} vs {len(ref_by_key)}"
        )

    max_delta = 0.0
    for row in computed_rows:
        key = (row["system_id"], row["query_id"])
        if key not in ref_by_key:
            raise ValueError(f"Stage 5 parity missing key: {key}")
        ref = ref_by_key[key]
        for m in METRICS:
            delta = abs(float(row[m]) - float(ref[m]))
            if delta > max_delta:
                max_delta = delta
            if delta > tol:
                raise ValueError(
                    f"Stage 5 parity failed for {key} ({m}): "
                    f"got {row[m]}, expected {ref[m]} (delta={delta:.3e} > {tol:.1e})"
                )
    return max_delta


def _load_una_mt_map(path: Path) -> dict[str, str]:
    """Load additive 15 non-English UNA translations if present."""
    if not path.exists():
        return {}
    rows = _load_jsonl(path)
    out: dict[str, str] = {}
    for r in rows:
        if r.get("status") != "ok" or not r.get("translated_text"):
            raise ValueError(f"Invalid UNA translation row for {r.get('question_id')}: {r}")
        out[r["question_id"]] = str(r["translated_text"])
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 6 Milestone A: BM25 Context Materialization")
    parser.add_argument(
        "--require-una-mt",
        action="store_true",
        help="Fail if una_translations_indictrans2_v1.jsonl is missing or incomplete.",
    )
    args = parser.parse_args()

    snap = load_and_validate_snapshot(
        snapshot_dir=SNAPSHOT_DIR,
        pages_path=PAGES_PATH,
        expected_corpus_sha256=CORPUS_SHA256,
        require_corpus_checksum=True,
    )
    primary_144 = load_primary_144_questions(SNAPSHOT_DIR, snap.all_questions)

    pages = load_pages(PAGES_PATH)
    chunks = chunk_corpus(
        pages, ChunkConfig(strategy="fixed_token", chunk_size=512, overlap=64)
    )
    if len(chunks) != 529:
        raise ValueError(f"Expected 529 fixed_token chunks, got {len(chunks)}")

    mt_ans_translator = PretranslatedArtifactTranslator(
        artifact_path=STAGE5_TRANSLATIONS_PATH,
        expected_questions=snap.questions,
        expected_snapshot_version=snap.version_id,
        require_complete=True,
    )
    una_mt_map = _load_una_mt_map(UNA_TRANSLATIONS_PATH)
    if args.require_una_mt and len(una_mt_map) != 15:
        raise FileNotFoundError(
            f"Expected 15 non-English UNA translations at {UNA_TRANSLATIONS_PATH}, "
            f"found {len(una_mt_map)}."
        )

    oracle_translator = OracleEnglishTranslator(primary_144)
    retriever = BM25Retriever(chunks)

    rel_count_by_base: dict[str, int] = {}
    for q in snap.questions:
        bid = q["base_id"]
        if bid not in rel_count_by_base:
            rel_count_by_base[bid] = sum(1 for c in chunks if is_chunk_relevant(c, q))

    context_rows: list[dict[str, Any]] = []
    parity_rows: list[dict[str, Any]] = []
    missing_una_mt_qids: list[str] = []

    conditions = [
        ("bm25_native", "native"),
        ("bm25_mt", "mt"),
        ("bm25_oracle", "oracle"),
    ]

    for system_id, cond in conditions:
        for q in primary_144:
            qid = q["question_id"]
            lang = q["question_language"]
            answerable = bool(q.get("answerable", False))

            # Oracle EN is evaluated on the 108 non-English queries for Stage 6 contexts,
            # while Stage 5 parity also evaluates the 31 English answerable queries.
            if cond == "native":
                query_text = q["question"]
                is_oracle = False
                is_identity = False
            elif cond == "mt":
                if answerable:
                    tr = mt_ans_translator.translate_question(q, target_lang="en")
                    query_text = tr.translated_text
                    is_oracle = False
                    is_identity = tr.is_identity
                else:
                    if lang == "en":
                        query_text = q["question"]
                        is_oracle = False
                        is_identity = True
                    elif qid in una_mt_map:
                        query_text = una_mt_map[qid]
                        is_oracle = False
                        is_identity = False
                    else:
                        missing_una_mt_qids.append(qid)
                        continue
            else:  # oracle
                tr = oracle_translator.translate(
                    q["question"],
                    source_lang=lang,
                    target_lang="en",
                    base_id=q["base_id"],
                )
                query_text = tr.translated_text
                is_oracle = tr.is_oracle
                is_identity = tr.is_identity

            t0 = time.perf_counter()
            hits = retriever.retrieve(query_text, top_k=10)
            ret_ms = (time.perf_counter() - t0) * 1000.0

            if answerable:
                scored = score_query_results(
                    q, hits, latency_ms=ret_ms, total_relevant=rel_count_by_base[q["base_id"]]
                )
                parity_rows.append(
                    {
                        "system_id": system_id,
                        "retriever": "bm25",
                        "condition": cond,
                        "query_id": qid,
                        "base_id": q["base_id"],
                        "lang": lang,
                        "recall_at_5": scored["recall_at_5"],
                        "recall_at_10": scored["recall_at_10"],
                        "mrr": scored["mrr"],
                        "ndcg_at_10": scored["ndcg_at_10"],
                    }
                )

            # For Stage 6 materialized contexts: include all 144 for native/mt,
            # and the 108 non-English queries for oracle_en.
            if cond == "oracle" and lang == "en":
                continue

            context_rows.append(
                {
                    "snapshot_version": snap.version_id,
                    "system_id": system_id,
                    "retriever": "bm25",
                    "condition": cond,
                    "retrieval_config": {
                        "retriever": "BM25Retriever",
                        "chunking_strategy": "fixed_token",
                        "chunk_size": 512,
                        "overlap": 64,
                        "top_k": 10,
                    },
                    "query_id": qid,
                    "base_id": q["base_id"],
                    "lang": lang,
                    "answerable": answerable,
                    "is_oracle": is_oracle,
                    "is_identity": is_identity,
                    "original_question": q["question"],
                    "retrieval_query": query_text,
                    "retrieval_latency_ms": round(ret_ms, 4),
                    "retrieved_chunks": [
                        {
                            "rank": h.rank,
                            "score": float(h.score),
                            "chunk_id": h.chunk_id,
                            "doc_id": h.doc_id,
                            "source_page_numbers": list(h.source_page_numbers),
                            "chunk_text": h.chunk_text,
                        }
                        for h in hits
                    ],
                }
            )

    max_delta = verify_stage5_parity(parity_rows, STAGE5_BM25_CSV, tol=PARITY_TOL)
    print(
        f"Stage 5 BM25 parity PASSED (372 rows): max_abs_delta = {max_delta:.3e} <= {PARITY_TOL:.1e}"
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_jsonl = OUT_DIR / "bm25_top10_contexts.jsonl"
    with open(out_jsonl, "w", encoding="utf-8") as f:
        for row in context_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "snapshot_version": snap.version_id,
        "output_file": str(out_jsonl),
        "n_context_rows": len(context_rows),
        "missing_una_mt_query_ids": missing_una_mt_qids,
        "una_mt_complete": len(missing_una_mt_qids) == 0,
        "stage5_parity": {
            "reference_csv": str(STAGE5_BM25_CSV),
            "n_rows_checked": len(parity_rows),
            "max_abs_delta": max_delta,
            "tolerance": PARITY_TOL,
            "passed": True,
        },
        "checksums_sha256": {
            **snap.checksums,
            "translations_indictrans2_v1.jsonl": sha256_file(STAGE5_TRANSLATIONS_PATH),
            "bm25_top10_contexts.jsonl": sha256_file(out_jsonl),
        },
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "rank_bm25": importlib.metadata.version("rank_bm25"),
        },
    }
    if UNA_TRANSLATIONS_PATH.exists():
        manifest["checksums_sha256"]["una_translations_indictrans2_v1.jsonl"] = sha256_file(
            UNA_TRANSLATIONS_PATH
        )

    manifest_path = OUT_DIR / "bm25_contexts_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(context_rows)} BM25 context rows to {out_jsonl}")
    if missing_una_mt_qids:
        print(
            f"NOTE: {len(missing_una_mt_qids)} non-English UNA bm25_mt rows skipped pending "
            f"{UNA_TRANSLATIONS_PATH.name}."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
