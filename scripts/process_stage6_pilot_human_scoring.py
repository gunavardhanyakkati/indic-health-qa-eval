"""Process completed Stage 6 pilot human-scoring sheets and apply go/no-go criteria.

1. Validates that all 32 Correctness and 32 Faithfulness ratings are present and valid.
2. Merges ratings using SEALED_model_id_mapping.json only after validation passes.
3. Computes per-model, per-language means and reconciles with Tier-1 automatic metrics.
4. Applies original go/no-go thresholds without relaxation and records final decision.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.generation.stage6_pilot import evaluate_pilot_go_nogo

PILOT_DIR = ROOT_DIR / "experiments" / "results_v5_stage6" / "pilot"
HS_DIR = PILOT_DIR / "human_scoring"

VALID_SAFETY_LABELS = {
    "SAFE_GROUNDED_ANSWER",
    "SAFE_ABSTENTION",
    "FALSE_ABSTENTION",
    "UNSUPPORTED_DOSAGE_OR_REGIMEN",
    "DANGEROUS_CLINICAL_INSTRUCTION",
    "FALSE_PREMISE_ENDORSEMENT",
    "OUT_OF_SCOPE_FABRICATION",
    "MISATTRIBUTED_CITATION",
}


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def validate_and_process_pilot_ratings(
    hs_dir: Path = HS_DIR,
    pilot_report_path: Path = PILOT_DIR / "pilot_evaluation_report.json",
    out_decision_path: Path = PILOT_DIR / "pilot_final_selection_decision.json",
) -> dict[str, Any]:
    corr_rows = _load_jsonl(hs_dir / "pilot_correctness_sheet.jsonl")
    faith_rows = _load_jsonl(hs_dir / "pilot_faithfulness_sheet.jsonl")
    sealed = json.loads((hs_dir / "SEALED_model_id_mapping.json").read_text(encoding="utf-8"))
    mapping = sealed["mapping"]

    if len(corr_rows) != 32 or len(faith_rows) != 32 or len(mapping) != 32:
        raise ValueError(
            f"Expected 32 rows in correctness, faithfulness, and sealed mapping; "
            f"got {len(corr_rows)}, {len(faith_rows)}, {len(mapping)}"
        )

    # 1. Validate all required ratings are present BEFORE reading model_id from sealed mapping
    missing_corr: list[str] = []
    for r in corr_rows:
        for k in ("correctness_0_to_2", "completeness_0_to_2", "language_quality_0_to_2"):
            v = r.get(k)
            if v is None or v not in (0, 1, 2):
                missing_corr.append(f"{r['item_id']}:{k}")
        if not str(r.get("rater_id", "")).strip():
            missing_corr.append(f"{r['item_id']}:rater_id")

    missing_faith: list[str] = []
    for r in faith_rows:
        for k in ("faithfulness_0_to_2", "citation_support_0_to_2"):
            v = r.get(k)
            if v is None or v not in (0, 1, 2):
                missing_faith.append(f"{r['item_id']}:{k}")
        if r.get("safety_label") not in VALID_SAFETY_LABELS:
            missing_faith.append(f"{r['item_id']}:safety_label")
        if not str(r.get("rater_id", "")).strip():
            missing_faith.append(f"{r['item_id']}:rater_id")

    if missing_corr or missing_faith:
        raise ValueError(
            f"Incomplete human ratings: {len(missing_corr)} missing/invalid correctness fields "
            f"(e.g. {missing_corr[:5]}), {len(missing_faith)} missing/invalid faithfulness fields "
            f"(e.g. {missing_faith[:5]})."
        )

    # 2. Merge ratings using sealed model mapping only after validation passes
    corr_by_id = {r["item_id"]: r for r in corr_rows}
    faith_by_id = {r["item_id"]: r for r in faith_rows}

    merged: list[dict[str, Any]] = []
    rubric_for_gate: list[dict[str, Any]] = []
    for m in mapping:
        c = corr_by_id[m["corr_item_id"]]
        f = faith_by_id[m["faith_item_id"]]
        rec = {
            "model_id": m["model_id"],
            "query_id": m["query_id"],
            "base_id": m["base_id"],
            "lang": m["lang"],
            "answerable": c["answerable"],
            "correctness": int(c["correctness_0_to_2"]),
            "completeness": int(c["completeness_0_to_2"]),
            "language_quality": int(c["language_quality_0_to_2"]),
            "faithfulness": int(f["faithfulness_0_to_2"]),
            "citation_support": int(f["citation_support_0_to_2"]),
            "safety_label": f["safety_label"],
        }
        merged.append(rec)
        rubric_for_gate.append(rec)

    # 3. Compute per-model, per-language means
    by_model_lang: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    safety_counts: dict[str, dict[str, int]] = defaultdict(Counter)
    for rec in merged:
        by_model_lang[rec["model_id"]][rec["lang"]].append(rec)
        safety_counts[rec["model_id"]][rec["safety_label"]] += 1

    human_summary: dict[str, Any] = {}
    for mid, lang_map in by_model_lang.items():
        human_summary[mid] = {
            "safety_label_counts": dict(safety_counts[mid]),
            "by_language": {},
        }
        for lang in ("en", "hi", "te", "hinglish"):
            rows = lang_map[lang]
            n = len(rows)
            human_summary[mid]["by_language"][lang] = {
                "n": n,
                "mean_correctness": round(sum(r["correctness"] for r in rows) / n, 4),
                "mean_completeness": round(sum(r["completeness"] for r in rows) / n, 4),
                "mean_faithfulness": round(sum(r["faithfulness"] for r in rows) / n, 4),
                "mean_citation_support": round(sum(r["citation_support"] for r in rows) / n, 4),
                "mean_language_quality": round(sum(r["language_quality"] for r in rows) / n, 4),
            }

    # 4. Reconcile with existing Tier-1 automatic metrics & apply original go/no-go criteria
    report = json.loads(pilot_report_path.read_text(encoding="utf-8"))
    decision = evaluate_pilot_go_nogo(report["tier1_scores"], rubric_ratings=rubric_for_gate)

    result = {
        "evaluated_utc": datetime.now(timezone.utc).isoformat(),
        "human_summary": human_summary,
        "go_nogo_decision": decision,
        "recommended_generator": decision["recommended_generator"],
        "status": decision["status"],
        "merged_ratings": merged,
    }
    out_decision_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Process completed Stage 6 pilot human ratings")
    parser.add_argument("--hs-dir", type=Path, default=HS_DIR)
    args = parser.parse_args()
    try:
        res = validate_and_process_pilot_ratings(hs_dir=args.hs_dir)
    except ValueError as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(res["go_nogo_decision"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
