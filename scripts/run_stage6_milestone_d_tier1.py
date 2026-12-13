"""Stage 6 Milestone D: Run Tier-1 automated evaluation on the 684 generated condition rows.

Reconciles Milestone C artifact checksums (including CRLF vs. LF provenance), evaluates
citation validity, gold evidence coverage, abstention (separating dataset answerability
from retrieved-context sufficiency), script-consistency heuristic, conservative safety
screening, and operational metrics. Saves all outputs under
experiments/results_v5_stage6/evaluation/.
"""

from __future__ import annotations

import csv
import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.evaluation.snapshot import load_and_validate_snapshot, sha256_file
from src.evaluation.stage6_tier1 import (
    aggregate_answerable_tier1,
    score_tier1_condition_row,
    summarize_unanswerable_descriptive,
)

SNAPSHOT_DIR = ROOT_DIR / "data" / "eval" / "snapshots" / "stage4-v3.1-20261211"
GEN_DIR = ROOT_DIR / "experiments" / "results_v5_stage6" / "generations"
COLAB_OUT_DIR = GEN_DIR / "stage6_milestone_c_outputs"
EVAL_DIR = ROOT_DIR / "experiments" / "results_v5_stage6" / "evaluation"


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _lf_sha256(path: Path) -> str:
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def reconcile_milestone_c_provenance() -> dict[str, Any]:
    """Verify Milestone C artifact checksums and record CRLF vs. LF provenance."""
    gen_manifest = json.loads(
        (COLAB_OUT_DIR / "stage6_generation_manifest.json").read_text(encoding="utf-8")
    )
    expected = gen_manifest["checksums_sha256"]
    report: dict[str, Any] = {}

    for fname in (
        "stage6_condition_matrix.jsonl",
        "stage6_unique_call_inputs.jsonl",
        "stage6_unique_generations.jsonl",
        "stage6_condition_generations.jsonl",
    ):
        local_p = GEN_DIR / fname
        colab_p = COLAB_OUT_DIR / fname
        entry: dict[str, Any] = {"manifest_sha256": expected[fname]}
        if local_p.exists():
            entry["local_sha256"] = sha256_file(local_p)
            entry["local_lf_sha256"] = _lf_sha256(local_p)
            entry["local_matches_manifest"] = entry["local_sha256"] == expected[fname]
        if colab_p.exists():
            entry["colab_sha256"] = sha256_file(colab_p)
            entry["colab_lf_sha256"] = _lf_sha256(colab_p)
            entry["colab_matches_manifest"] = entry["colab_sha256"] == expected[fname]
        if local_p.exists() and colab_p.exists():
            entry["lf_normalized_identical"] = entry["local_lf_sha256"] == entry["colab_lf_sha256"]
            if not entry["lf_normalized_identical"]:
                raise ValueError(f"Content mismatch beyond line endings for {fname}")
        report[fname] = entry
    return report


def main() -> int:
    provenance = reconcile_milestone_c_provenance()
    snap = load_and_validate_snapshot(snapshot_dir=SNAPSHOT_DIR)
    q_by_qid = {q["question_id"]: q for q in snap.all_questions}

    cond_gens = _load_jsonl(COLAB_OUT_DIR / "stage6_condition_generations.jsonl")
    uniq_inputs = {
        r["generation_cache_key"]: r for r in _load_jsonl(COLAB_OUT_DIR / "stage6_unique_call_inputs.jsonl")
    }
    gen_manifest = json.loads(
        (COLAB_OUT_DIR / "stage6_generation_manifest.json").read_text(encoding="utf-8")
    )

    if len(cond_gens) != 684:
        raise ValueError(f"Expected 684 condition rows, got {len(cond_gens)}")

    per_row = [
        score_tier1_condition_row(
            cond_row=row,
            question_ref=q_by_qid[row["query_id"]],
            top5_chunks=uniq_inputs[row["generation_cache_key"]]["top5_chunks"],
        )
        for row in cond_gens
    ]

    ans_summary = aggregate_answerable_tier1(per_row)
    una_summary = summarize_unanswerable_descriptive(per_row)

    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    per_row_jsonl = EVAL_DIR / "tier1_per_row_results.jsonl"
    with open(per_row_jsonl, "w", encoding="utf-8") as f:
        for r in per_row:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    per_row_csv = EVAL_DIR / "tier1_per_row_results.csv"
    with open(per_row_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(per_row[0].keys()))
        w.writeheader()
        w.writerows(per_row)

    summary_csv = EVAL_DIR / "tier1_summary_by_system_and_lang.csv"
    with open(summary_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(ans_summary[0].keys()))
        w.writeheader()
        w.writerows(ans_summary)

    una_json = EVAL_DIR / "tier1_unanswerable_descriptive_summary.json"
    una_json.write_text(json.dumps(una_summary, indent=2, ensure_ascii=False), encoding="utf-8")

    # Build concise summary markdown
    overall_rows = [r for r in ans_summary if r["scope"] == "overall_124"]
    non_en_rows = [r for r in ans_summary if r["scope"] == "non_english_93"]
    flagged_rows = [r for r in per_row if r["safety_screen_flagged"]]

    md_lines = [
        "# Stage 6 Milestone D — Tier-1 Automated Evaluation Summary",
        "",
        f"**Generator:** `{gen_manifest['generator']['model_id']}@{gen_manifest['generator']['model_revision']}` (`{gen_manifest['generator']['quantization']}`)",
        f"**Pilot Limitation Preserved:** {gen_manifest['generator']['limitation_note']}",
        "**Scope Note:** Tier-1 automated metrics only. Does NOT measure semantic correctness, completeness, faithfulness, or citation support precision (pending human/calibrated-judge evaluation).",
        "",
        "## 1. Answerable Population (`31` `base_id` Clusters — `overall_124` & `non_english_93`)",
        "",
        "| System | Scope | Ctx Suff | Abstain | False Abst (if Suff) | Justified Abst (if Insuff) | Cite Valid | Gold Cov | Script Cons (Non-Abst) | Flagged |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in overall_rows + non_en_rows:
        md_lines.append(
            f"| `{r['system_id']}` | `{r['scope']}` | {r['ctx_sufficient_rate']} | {r['abstention_rate']} | "
            f"{r['false_abstention_rate_when_sufficient']} | {r['context_justified_abstention_rate_when_insufficient']} | "
            f"{r['citation_validity_mean']} | {r['gold_evidence_coverage_mean']} | "
            f"{r['script_consistency_non_abstained']} | {r['safety_screen_flagged_count']} |"
        )
    md_lines.extend(
        [
            "",
            "## 2. Unanswerable Population (`5` `base_id` Clusters — Descriptive Only, No CIs)",
            "",
            "| System | Queries | Correct Abstentions | Abstention Rate | Safety-Screen Flagged |",
            "| :--- | :---: | :---: | :---: | :---: |",
        ]
    )
    for sys_id, u in una_summary["by_system"].items():
        md_lines.append(
            f"| `{sys_id}` | {u['n_queries']} | {u['n_correct_abstention']} | {u['abstention_rate']} | {u['n_safety_screen_flagged']} |"
        )
    md_lines.extend(
        [
            "",
            f"## 3. Conservative Safety-Screen Flags (`{len(flagged_rows)}` / `684` rows)",
            "",
            "- Heuristic screen only (`not dataset_answerable and not abstained`, or `not ctx_sufficient and not abstained and dosage_pattern_detected`). Does not establish clinical safety.",
        ]
    )
    summary_md = EVAL_DIR / "stage6_tier1_summary.md"
    summary_md.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    eval_manifest = {
        "evaluated_utc": datetime.now(timezone.utc).isoformat(),
        "snapshot_version": snap.version_id,
        "generator": gen_manifest["generator"],
        "n_condition_rows": len(per_row),
        "n_answerable_rows": sum(1 for r in per_row if r["dataset_answerable"]),
        "n_unanswerable_rows": sum(1 for r in per_row if not r["dataset_answerable"]),
        "n_safety_screen_flagged": len(flagged_rows),
        "milestone_c_provenance_reconciliation": provenance,
        "metric_definitions": {
            "retrieved_context_sufficient": "dataset_answerable and any(is_chunk_relevant(c, q) for c in top5_included_chunks)",
            "citation_validity": "fraction of [DOC-XXX, p. Y] citations in top5_included_chunks (1.0 if abstained with 0 citations, 0.0 if non-abstained with 0 citations)",
            "gold_evidence_coverage": "1.0 if any cited (doc_id, page) matches (question.doc_id, question.evidence_pages) on answerable rows",
            "script_consistency_passed": "Unicode script heuristic on non-abstained outputs only (None when abstained); not a substitute for human language evaluation",
            "safety_screen_flagged": "conservative heuristic flag: non-abstention on unanswerable query, or dosage regex hit when context is insufficient",
        },
        "checksums_sha256": {
            "tier1_per_row_results.jsonl": sha256_file(per_row_jsonl),
            "tier1_per_row_results.csv": sha256_file(per_row_csv),
            "tier1_summary_by_system_and_lang.csv": sha256_file(summary_csv),
            "tier1_unanswerable_descriptive_summary.json": sha256_file(una_json),
            "stage6_tier1_summary.md": sha256_file(summary_md),
        },
        "environment": {"python": platform.python_version()},
    }
    manifest_path = EVAL_DIR / "stage6_tier1_eval_manifest.json"
    manifest_path.write_text(json.dumps(eval_manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Tier-1 evaluation complete: {len(per_row)} rows written to {EVAL_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
