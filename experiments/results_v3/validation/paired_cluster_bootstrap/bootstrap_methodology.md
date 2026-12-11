# Stage 4.5 — Paired Cluster Bootstrap Methodology

**Date:** 2026-12-11  
**Implementation:** [`src/evaluation/cluster_bootstrap.py`](file:///c:/project/indic-health-qa-eval/src/evaluation/cluster_bootstrap.py), [`scripts/run_stage4_5_bootstrap.py`](file:///c:/project/indic-health-qa-eval/scripts/run_stage4_5_bootstrap.py)

---

## 1. Sampling Unit and Rationale

- **Sampling Unit:** `base_id` (`31` independent answerable base questions from `stage4-v3.1-20261211`).
- **Rationale:** Each `base_id` has `4` parallel language variants (`en`, `hi`, `te`, `hinglish`) targeting the exact same underlying clinical-guideline passage and `evidence_pages`. Treating all `124` query rows as independent observations would underestimate variance by ignoring within-question correlation across languages.

## 2. Clusters, Query Rows, and Pairing Strategy

- **Independent Clusters:** `31` `base_id` clusters (`124` total answerable `primary_eval` rows; `31` per language).
- **Cluster Preservation:** In each bootstrap replicate, `31` `base_id`s are drawn with replacement. Whenever a `base_id` is drawn, all `4` of its language variants are included together.
- **Exact Pairing:** Within each replicate `r ∈ {0, ..., 4999}`, the **exact same vector of `31` sampled `base_id` indices** is applied simultaneously to `bm25`, `BAAI/bge-m3`, `intfloat/multilingual-e5-base`, and `sentence-transformers/paraphrase-multilingual-mpnet-base-v2`. Paired differences (`neural_metric_r - bm25_metric_r`) are computed per replicate on those identical resampled clusters.

## 3. Metric Definitions

All metrics use [`src/evaluation/metrics.py`](file:///c:/project/indic-health-qa-eval/src/evaluation/metrics.py) without modification:
- **Recall@K (`Recall@5`, `Recall@10`):** **Binary hit@K** (`1.0` if at least one page-relevant chunk appears in the top `K`, `0.0` otherwise; per-query denominator = `1`).
- **MRR:** Reciprocal rank `1 / rank` of the first page-relevant chunk within `top_k=10` (`0.0` if none).
- **nDCG@10:** Binary-relevance DCG@10 normalized by corpus-level IDCG@10 (`n_ideal = min(10, |relevant_chunk_ids|)`).

## 4. Confidence Interval Method, Seed, and Replicates

- **Method:** Non-parametric 95% percentile bootstrap confidence interval (`2.5`th and `97.5`th percentiles of the `5,000` replicate means/differences).
- **Replicates:** `5,000`
- **Random Seed:** `42` (`numpy.random.default_rng(42)`)

## 5. Limitations

- **Modest Cluster Count (`N = 31`):** With `31` independent `base_id` clusters, confidence intervals—especially for single-language exploratory subsets (`n = 31` queries)—are relatively wide, and discrete `1/31` step sizes in binary Recall@K produce quantized endpoints.
- **Exploratory Language Subsets:** Per-language paired comparisons are not adjusted for multiple comparisons and should be treated as exploratory.
- **Scope:** Retrieval-only evaluation on `stage4-v3.1-20261211`; this is **not** clinical validation.
