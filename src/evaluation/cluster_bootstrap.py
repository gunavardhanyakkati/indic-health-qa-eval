"""Paired cluster bootstrap validation grouped by base_id."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import numpy as np

METRICS: tuple[str, ...] = ("recall_at_5", "recall_at_10", "mrr", "ndcg_at_10")
LANGUAGES: tuple[str, ...] = ("en", "hi", "te", "hinglish")
SCOPES: tuple[str, ...] = ("overall", "en", "hi", "te", "hinglish")


@dataclass(frozen=True)
class ValidatedPairedData:
    """Validated paired per-query metric matrices aligned by cluster and language."""

    models: tuple[str, ...]
    baseline_model: str
    clusters: tuple[str, ...]
    # values[model][metric] -> shape (n_clusters, 4) ordered by LANGUAGES
    values: dict[str, dict[str, np.ndarray]]
    n_queries: int


def _load_csv_rows(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_and_validate_paired_results(
    bm25_csv: Path,
    neural_csv: Path,
    manifest_jsonl: Path,
    questions_jsonl: Path | None = None,
    baseline_name: str = "bm25",
    expected_clusters: int = 31,
) -> ValidatedPairedData:
    """Load BM25 and neural per-query CSVs and strictly validate pairing invariants."""
    bm25_rows = _load_csv_rows(bm25_csv)
    neural_rows = _load_csv_rows(neural_csv)
    manifest_rows = _load_jsonl(manifest_jsonl)

    elig_by_qid = {r["question_id"]: r["eligibility_group"] for r in manifest_rows}
    ans_by_qid: dict[str, bool] = {}
    if questions_jsonl is not None:
        for q in _load_jsonl(questions_jsonl):
            ans_by_qid[q["question_id"]] = bool(q.get("answerable", False))

    # 1. Validate BM25 rows: no duplicates, expected count
    bm25_by_qid: dict[str, dict[str, str]] = {}
    for r in bm25_rows:
        qid = r["query_id"]
        if qid in bm25_by_qid:
            raise ValueError(f"Duplicate BM25 query_id detected: {qid}")
        bm25_by_qid[qid] = r

    expected_queries = expected_clusters * len(LANGUAGES)
    if len(bm25_by_qid) != expected_queries:
        raise ValueError(
            f"Expected {expected_queries} unique BM25 query IDs, got {len(bm25_by_qid)}"
        )

    # 2. Validate neural rows grouped by model_id: no duplicates, exact query_id parity
    neural_by_model: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
    for r in neural_rows:
        mid = r["model_id"]
        qid = r["query_id"]
        if qid in neural_by_model[mid]:
            raise ValueError(f"Duplicate (model_id, query_id) pair: ({mid}, {qid})")
        neural_by_model[mid][qid] = r

    if not neural_by_model:
        raise ValueError("No neural model rows found in neural_per_query_results.csv")

    bm25_qids = set(bm25_by_qid.keys())
    for mid, qmap in neural_by_model.items():
        if len(qmap) != expected_queries:
            raise ValueError(
                f"Model {mid} has {len(qmap)} queries; expected {expected_queries}"
            )
        if set(qmap.keys()) != bm25_qids:
            missing = sorted(bm25_qids - set(qmap.keys()))
            extra = sorted(set(qmap.keys()) - bm25_qids)
            raise ValueError(
                f"Query ID mismatch for {mid}: missing={missing[:5]}, extra={extra[:5]}"
            )

    # 3. Validate eligibility, answerability, and consistent (base_id, lang) mapping
    cluster_langs: dict[str, dict[str, str]] = defaultdict(dict)
    lang_counts: dict[str, int] = defaultdict(int)
    for qid, b_row in bm25_by_qid.items():
        if elig_by_qid.get(qid) != "primary_eval":
            raise ValueError(
                f"Non-primary_eval query included: {qid} ({elig_by_qid.get(qid)})"
            )
        if ans_by_qid and not ans_by_qid.get(qid, False):
            raise ValueError(f"Unanswerable query included: {qid}")

        base_id = b_row["base_id"]
        lang = b_row["lang"]
        if lang not in LANGUAGES:
            raise ValueError(f"Unexpected language {lang!r} for {qid}")

        for mid, qmap in neural_by_model.items():
            n_row = qmap[qid]
            if n_row["base_id"] != base_id or n_row["lang"] != lang:
                raise ValueError(
                    f"Inconsistent (base_id, lang) for ({mid}, {qid}): "
                    f"({n_row['base_id']}, {n_row['lang']}) vs ({base_id}, {lang})"
                )

        if lang in cluster_langs[base_id]:
            raise ValueError(f"Duplicate language {lang} for base_id {base_id}")
        cluster_langs[base_id][lang] = qid
        lang_counts[lang] += 1

    if len(cluster_langs) != expected_clusters:
        raise ValueError(
            f"Expected {expected_clusters} unique base_ids, got {len(cluster_langs)}"
        )

    for base_id, lmap in cluster_langs.items():
        if set(lmap.keys()) != set(LANGUAGES):
            missing_l = sorted(set(LANGUAGES) - set(lmap.keys()))
            raise ValueError(
                f"base_id {base_id} missing language variants: {missing_l}"
            )

    for lang in LANGUAGES:
        if lang_counts[lang] != expected_clusters:
            raise ValueError(
                f"Expected {expected_clusters} queries for {lang}, got {lang_counts[lang]}"
            )

    clusters = tuple(sorted(cluster_langs.keys()))
    all_models = (baseline_name,) + tuple(sorted(neural_by_model.keys()))
    model_maps: dict[str, dict[str, dict[str, str]]] = {baseline_name: bm25_by_qid}
    model_maps.update(neural_by_model)

    values: dict[str, dict[str, np.ndarray]] = {}
    for mname in all_models:
        values[mname] = {}
        qmap = model_maps[mname]
        for metric in METRICS:
            mat = np.empty((len(clusters), len(LANGUAGES)), dtype=np.float64)
            for c_idx, base_id in enumerate(clusters):
                for l_idx, lang in enumerate(LANGUAGES):
                    qid = cluster_langs[base_id][lang]
                    mat[c_idx, l_idx] = float(qmap[qid][metric])
            values[mname][metric] = mat

    return ValidatedPairedData(
        models=all_models,
        baseline_model=baseline_name,
        clusters=clusters,
        values=values,
        n_queries=len(bm25_by_qid),
    )


def interpret_paired_ci(ci_lower: float, ci_upper: float) -> str:
    """Interpret a paired-difference 95% CI relative to zero."""
    if ci_lower > 0.0:
        return "improvement_over_bm25"
    if ci_upper < 0.0:
        return "worse_than_bm25"
    return "inconclusive_contains_zero"


def run_paired_cluster_bootstrap(
    data: ValidatedPairedData,
    replicates: int = 5000,
    seed: int = 42,
    ci: float = 0.95,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, dict[str, dict[str, np.ndarray]]]]:
    """Run paired cluster bootstrap over base_id clusters.

    Returns (metric_summary_rows, paired_diff_rows, replicate_arrays).
    replicate_arrays[model][scope][metric] has shape (replicates,).
    """
    n_clusters = len(data.clusters)
    rng = np.random.default_rng(seed)
    # Sample (replicates, n_clusters) once so every model shares exact sampled base_ids
    sampled_indices = rng.integers(0, n_clusters, size=(replicates, n_clusters))

    alpha = (1.0 - ci) / 2.0
    replicate_arrays: dict[str, dict[str, dict[str, np.ndarray]]] = {}
    metric_summary_rows: list[dict[str, Any]] = []

    for model in data.models:
        replicate_arrays[model] = {scope: {} for scope in SCOPES}
        for metric in METRICS:
            mat = data.values[model][metric]  # (n_clusters, 4)
            # Overall: mean across all sampled clusters and all 4 languages
            sampled_overall = mat[sampled_indices]  # (replicates, n_clusters, 4)
            boot_overall = sampled_overall.mean(axis=(1, 2))
            obs_overall = float(mat.mean())
            replicate_arrays[model]["overall"][metric] = boot_overall

            ci_lo, ci_hi = np.quantile(boot_overall, [alpha, 1.0 - alpha])
            metric_summary_rows.append(
                {
                    "model": model,
                    "scope": "overall",
                    "metric": metric,
                    "observed_value": round(obs_overall, 6),
                    "ci_lower": round(float(ci_lo), 6),
                    "ci_upper": round(float(ci_hi), 6),
                    "n_clusters": n_clusters,
                    "n_queries": data.n_queries,
                    "replicates": replicates,
                    "seed": seed,
                }
            )

            for l_idx, lang in enumerate(LANGUAGES):
                col = mat[:, l_idx]
                boot_lang = col[sampled_indices].mean(axis=1)
                obs_lang = float(col.mean())
                replicate_arrays[model][lang][metric] = boot_lang
                ci_lo, ci_hi = np.quantile(boot_lang, [alpha, 1.0 - alpha])
                metric_summary_rows.append(
                    {
                        "model": model,
                        "scope": lang,
                        "metric": metric,
                        "observed_value": round(obs_lang, 6),
                        "ci_lower": round(float(ci_lo), 6),
                        "ci_upper": round(float(ci_hi), 6),
                        "n_clusters": n_clusters,
                        "n_queries": n_clusters,
                        "replicates": replicates,
                        "seed": seed,
                    }
                )

    paired_diff_rows: list[dict[str, Any]] = []
    baseline = data.baseline_model
    for model in data.models:
        if model == baseline:
            continue
        for scope in SCOPES:
            for metric in METRICS:
                if scope == "overall":
                    obs_m = float(data.values[model][metric].mean())
                    obs_b = float(data.values[baseline][metric].mean())
                else:
                    l_idx = LANGUAGES.index(scope)
                    obs_m = float(data.values[model][metric][:, l_idx].mean())
                    obs_b = float(data.values[baseline][metric][:, l_idx].mean())

                obs_diff = obs_m - obs_b
                boot_diff = (
                    replicate_arrays[model][scope][metric]
                    - replicate_arrays[baseline][scope][metric]
                )
                ci_lo, ci_hi = np.quantile(boot_diff, [alpha, 1.0 - alpha])
                paired_diff_rows.append(
                    {
                        "model": model,
                        "baseline": baseline,
                        "scope": scope,
                        "metric": metric,
                        "observed_difference": round(obs_diff, 6),
                        "ci_lower": round(float(ci_lo), 6),
                        "ci_upper": round(float(ci_hi), 6),
                        "n_clusters": n_clusters,
                        "replicates": replicates,
                        "seed": seed,
                        "interpretation": interpret_paired_ci(float(ci_lo), float(ci_hi)),
                    }
                )

    return metric_summary_rows, paired_diff_rows, replicate_arrays


NON_ENGLISH_LANGUAGES: tuple[str, ...] = ("hi", "te", "hinglish")
STAGE5_SCOPES: tuple[str, ...] = ("overall_124", "non_english_93", "en", "hi", "te", "hinglish")


def interpret_contrast_ci(ci_lower: float, ci_upper: float) -> str:
    """Interpret a paired-difference 95% CI relative to zero."""
    if ci_lower > 0.0:
        return "positive_improvement"
    if ci_upper < 0.0:
        return "negative_worse"
    return "inconclusive_contains_zero"


def load_and_validate_stage5_systems(
    csv_paths: Sequence[Path],
    manifest_jsonl: Path,
    questions_jsonl: Path | None = None,
    allowed_base_ids: set[str] | None = None,
    expected_clusters: int = 31,
) -> ValidatedPairedData:
    """Load Stage 5 per-query CSVs (system_id keyed) and strictly validate pairing invariants."""
    manifest_rows = _load_jsonl(manifest_jsonl)
    elig_by_qid = {r["question_id"]: r["eligibility_group"] for r in manifest_rows}
    ans_by_qid: dict[str, bool] = {}
    if questions_jsonl is not None:
        for q in _load_jsonl(questions_jsonl):
            ans_by_qid[q["question_id"]] = bool(q.get("answerable", False))

    by_system: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
    for path in csv_paths:
        for r in _load_csv_rows(path):
            sid = r["system_id"]
            qid = r["query_id"]
            if qid in by_system[sid]:
                raise ValueError(f"Duplicate (system_id, query_id) pair: ({sid}, {qid})")
            if allowed_base_ids is not None and r["base_id"] not in allowed_base_ids:
                continue
            by_system[sid][qid] = r

    if not by_system:
        raise ValueError("No system rows found in Stage 5 CSV inputs.")

    systems = tuple(sorted(by_system.keys()))
    ref_sid = systems[0]
    ref_qmap = by_system[ref_sid]
    expected_queries = expected_clusters * len(LANGUAGES)
    if len(ref_qmap) != expected_queries:
        raise ValueError(
            f"System {ref_sid} has {len(ref_qmap)} queries; expected {expected_queries}"
        )

    ref_qids = set(ref_qmap.keys())
    for sid in systems[1:]:
        qmap = by_system[sid]
        if len(qmap) != expected_queries:
            raise ValueError(
                f"System {sid} has {len(qmap)} queries; expected {expected_queries}"
            )
        if set(qmap.keys()) != ref_qids:
            missing = sorted(ref_qids - set(qmap.keys()))
            extra = sorted(set(qmap.keys()) - ref_qids)
            raise ValueError(
                f"Query ID mismatch for {sid}: missing={missing[:5]}, extra={extra[:5]}"
            )

    cluster_langs: dict[str, dict[str, str]] = defaultdict(dict)
    lang_counts: dict[str, int] = defaultdict(int)
    for qid, ref_row in ref_qmap.items():
        if elig_by_qid.get(qid) != "primary_eval":
            raise ValueError(f"Non-primary_eval query included: {qid}")
        if ans_by_qid and not ans_by_qid.get(qid, False):
            raise ValueError(f"Unanswerable query included: {qid}")
        base_id = ref_row["base_id"]
        lang = ref_row["lang"]
        if lang not in LANGUAGES:
            raise ValueError(f"Unexpected language {lang!r} for {qid}")
        for sid in systems[1:]:
            row = by_system[sid][qid]
            if row["base_id"] != base_id or row["lang"] != lang:
                raise ValueError(
                    f"Inconsistent (base_id, lang) for ({sid}, {qid})"
                )
        if lang in cluster_langs[base_id]:
            raise ValueError(f"Duplicate language {lang} for base_id {base_id}")
        cluster_langs[base_id][lang] = qid
        lang_counts[lang] += 1

    if len(cluster_langs) != expected_clusters:
        raise ValueError(
            f"Expected {expected_clusters} unique base_ids, got {len(cluster_langs)}"
        )
    for base_id, lmap in cluster_langs.items():
        if set(lmap.keys()) != set(LANGUAGES):
            raise ValueError(f"base_id {base_id} missing language variants")

    clusters = tuple(sorted(cluster_langs.keys()))
    values: dict[str, dict[str, np.ndarray]] = {}
    for sid in systems:
        values[sid] = {}
        qmap = by_system[sid]
        for metric in METRICS:
            mat = np.empty((len(clusters), len(LANGUAGES)), dtype=np.float64)
            for c_idx, base_id in enumerate(clusters):
                for l_idx, lang in enumerate(LANGUAGES):
                    qid = cluster_langs[base_id][lang]
                    mat[c_idx, l_idx] = float(qmap[qid][metric])
            values[sid][metric] = mat

    return ValidatedPairedData(
        models=systems,
        baseline_model=ref_sid,
        clusters=clusters,
        values=values,
        n_queries=len(ref_qmap),
    )


def run_stage5_paired_bootstrap(
    data: ValidatedPairedData,
    contrasts: Sequence[tuple[str, str]],
    replicates: int = 5000,
    seed: int = 42,
    ci: float = 0.95,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Run Stage 5 paired cluster bootstrap across overall_124, non_english_93, and per-language."""
    n_clusters = len(data.clusters)
    rng = np.random.default_rng(seed)
    sampled_indices = rng.integers(0, n_clusters, size=(replicates, n_clusters))
    alpha = (1.0 - ci) / 2.0

    non_en_indices = [LANGUAGES.index(l) for l in NON_ENGLISH_LANGUAGES]
    replicate_arrays: dict[str, dict[str, dict[str, np.ndarray]]] = {}
    obs_values: dict[str, dict[str, dict[str, float]]] = {}
    summary_rows: list[dict[str, Any]] = []

    for sys_id in data.models:
        replicate_arrays[sys_id] = {s: {} for s in STAGE5_SCOPES}
        obs_values[sys_id] = {s: {} for s in STAGE5_SCOPES}
        for metric in METRICS:
            mat = data.values[sys_id][metric]  # (n_clusters, 4)

            scope_arrays: dict[str, tuple[float, np.ndarray, int]] = {
                "overall_124": (
                    float(mat.mean()),
                    mat[sampled_indices].mean(axis=(1, 2)),
                    n_clusters * 4,
                ),
                "non_english_93": (
                    float(mat[:, non_en_indices].mean()),
                    mat[:, non_en_indices][sampled_indices].mean(axis=(1, 2)),
                    n_clusters * 3,
                ),
            }
            for l_idx, lang in enumerate(LANGUAGES):
                col = mat[:, l_idx]
                scope_arrays[lang] = (
                    float(col.mean()),
                    col[sampled_indices].mean(axis=1),
                    n_clusters,
                )

            for scope, (obs_val, boot_arr, n_q) in scope_arrays.items():
                replicate_arrays[sys_id][scope][metric] = boot_arr
                obs_values[sys_id][scope][metric] = obs_val
                ci_lo, ci_hi = np.quantile(boot_arr, [alpha, 1.0 - alpha])
                summary_rows.append(
                    {
                        "system_id": sys_id,
                        "scope": scope,
                        "metric": metric,
                        "observed_value": round(obs_val, 6),
                        "ci_lower": round(float(ci_lo), 6),
                        "ci_upper": round(float(ci_hi), 6),
                        "n_clusters": n_clusters,
                        "n_queries": n_q,
                        "replicates": replicates,
                        "seed": seed,
                    }
                )

    contrast_rows: list[dict[str, Any]] = []
    for sys_a, sys_b in contrasts:
        if sys_a not in replicate_arrays or sys_b not in replicate_arrays:
            raise ValueError(f"Contrast systems not found: ({sys_a}, {sys_b})")
        for scope in STAGE5_SCOPES:
            for metric in METRICS:
                obs_diff = obs_values[sys_a][scope][metric] - obs_values[sys_b][scope][metric]
                boot_diff = (
                    replicate_arrays[sys_a][scope][metric]
                    - replicate_arrays[sys_b][scope][metric]
                )
                ci_lo, ci_hi = np.quantile(boot_diff, [alpha, 1.0 - alpha])
                contrast_rows.append(
                    {
                        "system_a": sys_a,
                        "system_b": sys_b,
                        "contrast": f"{sys_a} - {sys_b}",
                        "scope": scope,
                        "metric": metric,
                        "observed_difference": round(obs_diff, 6),
                        "ci_lower": round(float(ci_lo), 6),
                        "ci_upper": round(float(ci_hi), 6),
                        "n_clusters": n_clusters,
                        "replicates": replicates,
                        "seed": seed,
                        "interpretation": interpret_contrast_ci(float(ci_lo), float(ci_hi)),
                    }
                )

    return summary_rows, contrast_rows


def run_per_language_sensitivity_bootstrap(
    csv_paths: Sequence[Path],
    eligible_base_ids_by_lang: dict[str, set[str]],
    contrasts: Sequence[tuple[str, str]],
    replicates: int = 5000,
    seed: int = 42,
    ci: float = 0.95,
) -> list[dict[str, Any]]:
    """Run secondary per-language PASS/MINOR sensitivity without pooling across languages."""
    by_sys_lang: dict[str, dict[str, dict[str, dict[str, str]]]] = defaultdict(
        lambda: defaultdict(dict)
    )
    for path in csv_paths:
        for r in _load_csv_rows(path):
            lang = r["lang"]
            if lang not in eligible_base_ids_by_lang:
                continue
            if r["base_id"] in eligible_base_ids_by_lang[lang]:
                sid = r["system_id"]
                bid = r["base_id"]
                if bid in by_sys_lang[sid][lang]:
                    raise ValueError(f"Duplicate ({sid}, {lang}, {bid}) in sensitivity input")
                by_sys_lang[sid][lang][bid] = r

    alpha = (1.0 - ci) / 2.0
    rows: list[dict[str, Any]] = []

    for lang in sorted(eligible_base_ids_by_lang.keys()):
        expected_bases = sorted(eligible_base_ids_by_lang[lang])
        n_clusters = len(expected_bases)
        rng = np.random.default_rng(seed)
        sampled_indices = rng.integers(0, n_clusters, size=(replicates, n_clusters))

        for sys_a, sys_b in contrasts:
            if sys_a not in by_sys_lang or sys_b not in by_sys_lang:
                raise ValueError(f"Contrast systems not found: ({sys_a}, {sys_b})")
            if set(by_sys_lang[sys_a][lang].keys()) != set(expected_bases) or set(
                by_sys_lang[sys_b][lang].keys()
            ) != set(expected_bases):
                raise ValueError(f"Base ID mismatch in per-language sensitivity for {lang}")

            for metric in METRICS:
                vals_a = np.array(
                    [float(by_sys_lang[sys_a][lang][b][metric]) for b in expected_bases],
                    dtype=np.float64,
                )
                vals_b = np.array(
                    [float(by_sys_lang[sys_b][lang][b][metric]) for b in expected_bases],
                    dtype=np.float64,
                )
                obs_diff = float(vals_a.mean() - vals_b.mean())
                boot_diff = (
                    vals_a[sampled_indices].mean(axis=1)
                    - vals_b[sampled_indices].mean(axis=1)
                )
                ci_lo, ci_hi = np.quantile(boot_diff, [alpha, 1.0 - alpha])
                rows.append(
                    {
                        "system_a": sys_a,
                        "system_b": sys_b,
                        "contrast": f"{sys_a} - {sys_b}",
                        "scope": lang,
                        "metric": metric,
                        "observed_difference": round(obs_diff, 6),
                        "ci_lower": round(float(ci_lo), 6),
                        "ci_upper": round(float(ci_hi), 6),
                        "n_clusters": n_clusters,
                        "replicates": replicates,
                        "seed": seed,
                        "interpretation": interpret_contrast_ci(float(ci_lo), float(ci_hi)),
                    }
                )
    return rows
