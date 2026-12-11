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
