"""Run Stage 4.5 paired cluster bootstrap analysis over verified per-query outputs."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.evaluation.cluster_bootstrap import (
    METRICS,
    SCOPES,
    load_and_validate_paired_results,
    run_paired_cluster_bootstrap,
)


def main() -> None:
    audit_dir = ROOT_DIR / "experiments" / "results_v3" / "validation" / "final_metric_audit"
    snap_dir = ROOT_DIR / "data" / "eval" / "snapshots" / "stage4-v3.1-20261211"
    out_dir = ROOT_DIR / "experiments" / "results_v3" / "validation" / "paired_cluster_bootstrap"
    out_dir.mkdir(parents=True, exist_ok=True)

    data = load_and_validate_paired_results(
        bm25_csv=audit_dir / "bm25_per_query_results.csv",
        neural_csv=audit_dir / "neural_per_query_results.csv",
        manifest_jsonl=snap_dir / "benchmark_eligibility_manifest.jsonl",
        questions_jsonl=snap_dir / "questions.jsonl",
        baseline_name="bm25",
        expected_clusters=31,
    )

    metric_rows, diff_rows, rep_arrays = run_paired_cluster_bootstrap(
        data, replicates=5000, seed=42, ci=0.95
    )

    with open(out_dir / "bootstrap_metric_summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(metric_rows[0].keys()))
        w.writeheader()
        w.writerows(metric_rows)

    with open(out_dir / "paired_difference_summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(diff_rows[0].keys()))
        w.writeheader()
        w.writerows(diff_rows)

    with open(out_dir / "bootstrap_replicates.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["replicate", "model", "scope", "metric", "value"])
        for model in data.models:
            for scope in SCOPES:
                for metric in METRICS:
                    arr = rep_arrays[model][scope][metric]
                    for rep_idx, val in enumerate(arr):
                        w.writerow([rep_idx, model, scope, metric, f"{float(val):.6f}"])

    print(f"Wrote bootstrap outputs to {out_dir}")
    print("\n=== PAIRED DIFFERENCE SUMMARY (neural - bm25) ===")
    for r in diff_rows:
        print(
            f"{r['model']:58s} | {r['scope']:8s} | {r['metric']:12s} | "
            f"diff={r['observed_difference']:+.4f} [{r['ci_lower']:+.4f}, {r['ci_upper']:+.4f}] | "
            f"{r['interpretation']}"
        )


if __name__ == "__main__":
    main()
