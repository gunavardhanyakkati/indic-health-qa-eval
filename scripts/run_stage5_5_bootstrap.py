"""Stage 5.5 — Paired cluster bootstrap for Primary (31 clusters) and Sensitivity (21 + per-lang)."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.evaluation.cluster_bootstrap import (
    load_and_validate_stage5_systems,
    run_per_language_sensitivity_bootstrap,
    run_stage5_paired_bootstrap,
)

SNAPSHOT_DIR = ROOT_DIR / "data" / "eval" / "snapshots" / "stage4-v3.1-20261211"
AUDIT_PATH = ROOT_DIR / "experiments" / "results_v4_stage5" / "translation_quality_review_final_93.jsonl"
EVAL_DIR = ROOT_DIR / "experiments" / "results_v4_stage5" / "retrieval_eval"

BM25_CONTRASTS = [
    ("bm25_mt", "bm25_native"),
    ("bm25_oracle", "bm25_mt"),
]
FULL_CONTRASTS = [
    ("bm25_mt", "bm25_native"),
    ("bge_m3_mt", "bge_m3_native"),
    ("bm25_oracle", "bm25_mt"),
    ("bge_m3_oracle", "bge_m3_mt"),
    ("bge_m3_native", "bm25_mt"),
    ("bge_m3_mt", "bm25_mt"),
]


def _write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    bm25_csv = EVAL_DIR / "stage5_bm25_per_query.csv"
    bge_csv = EVAL_DIR / "stage5_bge_m3_per_query.csv"
    if not bm25_csv.exists():
        raise FileNotFoundError(f"Missing BM25 CSV: {bm25_csv}")

    csv_paths = [bm25_csv]
    contrasts = list(BM25_CONTRASTS)
    if bge_csv.exists():
        csv_paths.append(bge_csv)
        contrasts = list(FULL_CONTRASTS)

    # 1. Primary evaluation (all 31 clusters / 124 queries)
    primary_data = load_and_validate_stage5_systems(
        csv_paths=csv_paths,
        manifest_jsonl=SNAPSHOT_DIR / "benchmark_eligibility_manifest.jsonl",
        questions_jsonl=SNAPSHOT_DIR / "questions.jsonl",
        expected_clusters=31,
    )
    prim_summary, prim_contrasts = run_stage5_paired_bootstrap(
        primary_data, contrasts=contrasts, replicates=5000, seed=42, ci=0.95
    )
    _write_csv(EVAL_DIR / "stage5_summary_metrics.csv", prim_summary)
    _write_csv(EVAL_DIR / "stage5_paired_bootstrap_primary.csv", prim_contrasts)

    # 2. Sensitivity: 21-cluster strict cross-language PASS/MINOR intersection
    audit_rows = [json.loads(l) for l in AUDIT_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    all_bases = {r["base_id"] for r in audit_rows}
    fail_bases_any = {r["base_id"] for r in audit_rows if r["final_rating"] == "FAIL"}
    common_21 = all_bases - fail_bases_any
    assert len(common_21) == 21, f"Expected 21 common clusters, got {len(common_21)}"

    sens_data = load_and_validate_stage5_systems(
        csv_paths=csv_paths,
        manifest_jsonl=SNAPSHOT_DIR / "benchmark_eligibility_manifest.jsonl",
        questions_jsonl=SNAPSHOT_DIR / "questions.jsonl",
        allowed_base_ids=common_21,
        expected_clusters=21,
    )
    sens_summary, sens_contrasts = run_stage5_paired_bootstrap(
        sens_data, contrasts=contrasts, replicates=5000, seed=42, ci=0.95
    )
    _write_csv(EVAL_DIR / "stage5_sensitivity_summary_21.csv", sens_summary)
    _write_csv(EVAL_DIR / "stage5_paired_bootstrap_sensitivity_21.csv", sens_contrasts)

    # 3. Secondary per-language sensitivity (29 hi, 27 te, 25 hinglish; NO pooled overall)
    eligible_by_lang = {
        lang: {
            r["base_id"]
            for r in audit_rows
            if r["language"] == lang and r["final_rating"] in ("PASS", "MINOR")
        }
        for lang in ("hi", "te", "hinglish")
    }
    assert {k: len(v) for k, v in eligible_by_lang.items()} == {"hi": 29, "te": 27, "hinglish": 25}
    per_lang_sens = run_per_language_sensitivity_bootstrap(
        csv_paths=csv_paths,
        eligible_base_ids_by_lang=eligible_by_lang,
        contrasts=contrasts,
        replicates=5000,
        seed=42,
        ci=0.95,
    )
    _write_csv(EVAL_DIR / "stage5_sensitivity_per_language.csv", per_lang_sens)

    print(
        f"Stage 5.5 bootstrap complete ({len(csv_paths)} CSVs, {len(contrasts)} contrasts): "
        f"primary=31 clusters, sensitivity_21=21 clusters, per_lang={{hi:29, te:27, hinglish:25}}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
