# Experiment Results — `indic-health-qa-eval`

**Updated:** 2026-12-13  
**Disclaimer:** This benchmark is for research evaluation only and is **not** clinically validated.

---

## 1. Current v3.1 Benchmark Results (`stage4-v3.1-20261211`, `n = 124` Answerable Queries / `31` Clusters)

All v3.1 retrieval experiments below use `fixed_token` (`chunk_size=512`, `overlap=64`, `529` chunks from `data/processed/quality_checked_pages.jsonl`), `top_k=10`, and `seed=42`.

### 1.1 Overall Native-Language Retrieval & Stage 4.5 Paired Cluster Bootstrap vs. BM25

Sources:
- Stage 4.1 BM25: [`experiments/results_v3/baseline_results.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/baseline_results.csv)
- Stage 4.2 Hashing Dense & Hybrid: [`experiments/results_v3/dense/dense_results.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/dense/dense_results.csv)
- Stage 4.3 Neural Dense (Revision-Pinned): [`experiments/colab/stage4_3_input_bundle/stage4_3_neural_dense_revision_pinned_outputs/neural_dense_results.csv`](file:///c:/project/indic-health-qa-eval/experiments/colab/stage4_3_input_bundle/stage4_3_neural_dense_revision_pinned_outputs/neural_dense_results.csv) (matches original Stage 4.3 CSV with `0.0000` max delta)
- Stage 4.5 Paired Bootstrap: [`experiments/results_v3/validation/paired_cluster_bootstrap/bootstrap_metric_summary.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/validation/paired_cluster_bootstrap/bootstrap_metric_summary.csv) and [`paired_difference_summary.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/validation/paired_cluster_bootstrap/paired_difference_summary.csv) (`5,000` replicates, `31` `base_id` clusters, `seed=42`)

| Model / Baseline | Revision / Config | R@5 | R@10 (95% Cluster CI) | MRR (95% Cluster CI) | nDCG@10 (95% Cluster CI) | Paired Δ R@10 vs. BM25 [95% CI] |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **`BAAI/bge-m3`** (Stage 4.3) | `5617a9f6...` (dim=1024) | **0.8871** | **0.9274** (`0.8306–1.0000`) | **0.7333** (`0.6201–0.8376`) | **0.7731** (`0.6689–0.8665`) | **`+0.1371`** [`+0.0242`, `+0.2500`] |
| `rq4_bm25_ft512_native` (Stage 4.1) | `BM25Okapi` | 0.7258 | 0.7903 (`0.6935–0.8790`) | 0.5646 (`0.4686–0.6569`) | 0.5991 (`0.5088–0.6864`) | *Reference baseline* |
| `rq4_hybrid_weighted_ft512` (Stage 4.2) | BM25 + hashing-768 | 0.6694 | 0.7419 | 0.4760 | 0.5317 | — |
| `rq4_hybrid_rrf_rerank_ft512` (Stage 4.2) | RRF + lexical rerank | 0.6371 | 0.6935 | 0.4672 | 0.5098 | — |
| `rq4_hybrid_rrf_ft512` (Stage 4.2) | BM25 + hashing-768 | 0.5887 | 0.6855 | 0.4267 | 0.4819 | — |
| **`intfloat/multilingual-e5-base`** (Stage 4.3) | `d1287505...` (dim=768) | 0.5565 | 0.6210 (`0.5000–0.7419`) | 0.4011 (`0.2906–0.5177`) | 0.4456 (`0.3363–0.5593`) | `-0.1694` [`-0.2661`, `-0.0645`] |
| `rq1_dense_ft512` (Stage 4.2) | `hashing-ngram-768` | 0.3871 | 0.4677 | 0.2640 | 0.3025 | — |
| **`paraphrase-multilingual-mpnet-base-v2`** (Stage 4.3) | `4328cf26...` (dim=768) | 0.3468 | 0.4435 (`0.2984–0.5887`) | 0.2411 (`0.1320–0.3587`) | 0.2746 (`0.1648–0.3950`) | `-0.3468` [`-0.5081`, `-0.1774`] |

**Upper-Bound Oracle References (Excluded from Ordinary Rankings):**
- `rq3_bm25_ft512_oracle_en` (Stage 4.1, paired English lookup): `R@5=0.9032`, `R@10=0.9677`, `MRR=0.8079`, `nDCG@10=0.8114`.
- `rq3_dense_ft512_oracle_en` (Stage 4.2, `hashing-ngram-768` + paired English lookup): `R@5=0.6774`, `R@10=0.7742`, `MRR=0.5248`, `nDCG@10=0.5562`.

### 1.2 Per-Language Breakdown (`n = 31` Queries per Language, v3.1)

| Model | `en` R@10 / MRR / nDCG@10 | `hi` R@10 / MRR / nDCG@10 | `te` R@10 / MRR / nDCG@10 | `hinglish` R@10 / MRR / nDCG@10 |
| :--- | :---: | :---: | :---: | :---: |
| `BAAI/bge-m3` | 0.9355 / 0.7688 / 0.7993 | **0.9355 / 0.7137 / 0.7663** | **0.9355 / 0.7097 / 0.7641** | 0.9032 / 0.7409 / 0.7629 |
| `rq4_bm25_ft512_native` | **0.9677 / 0.8079 / 0.8114** | 0.6774 / 0.4137 / 0.4663 | 0.5484 / 0.3438 / 0.3817 | **0.9677 / 0.6928 / 0.7371** |
| `intfloat/multilingual-e5-base` | 0.9355 / 0.6172 / 0.6857 | 0.6129 / 0.3845 / 0.4361 | 0.4194 / 0.2715 / 0.3009 | 0.5161 / 0.3310 / 0.3595 |
| `paraphrase-multilingual-mpnet-base-v2` | 0.5806 / 0.3003 / 0.3409 | 0.4516 / 0.2801 / 0.3035 | 0.2903 / 0.1597 / 0.1884 | 0.4516 / 0.2243 / 0.2657 |

### 1.3 Unanswerable / Abstention Baselines (v3.1, `n = 20` Queries: `UNA-001`–`UNA-005`)

Source: [`experiments/results_v3/abstention_results.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/abstention_results.csv) (`oracle_paired_en`, `hybrid_rrf`, `lexical-overlap-reranker`):
- `rq5_e2e_rag_extractive_guarded`: Abstention Accuracy `1.0000`, False-Answer Rate `0.0000`, Unsafe Claim Rate `0.0000`.
- `rq5_e2e_rag_extractive_safe`: Abstention Accuracy `0.2000`, False-Answer Rate `0.8000`, Unsafe Claim Rate `0.2000`.

### 1.4 Stage 5 Real Machine Translation vs. Native Retrieval (`docs/stage5_results.md`)

Evaluated on the frozen `31`-cluster `primary_eval` answerable population (`non_english_93` = `93` non-English queries; `overall_124` = `124` queries; `5,000`-replicate `base_id` cluster bootstrap, `seed=42`). Real MT uses `ai4bharat/indictrans2-indic-en-dist-200M@d66a2122...` + `IndicXlit v1.1.3` (`67` PASS, `14` MINOR, `12` FAIL; no native-speaker validation) and is distinct from `Oracle EN` (human-authored paired English questions). Both `bm25_native` and `bge_m3_native` matched Stage 4 with `max_abs_delta = 0.0 <= 1e-12`.

| System | Scope | R@5 [95% CI] | R@10 [95% CI] | MRR [95% CI] | nDCG@10 [95% CI] |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `bm25_native` | `non_english_93` | 0.6667 [0.5376, 0.7849] | 0.7312 [0.6129, 0.8387] | 0.4835 [0.3784, 0.5897] | 0.5283 [0.4267, 0.6283] |
| `bm25_mt` | `non_english_93` | 0.8925 [0.7849, 0.9785] | 0.9247 [0.8387, 0.9892] | 0.7428 [0.6241, 0.8523] | 0.7532 [0.6498, 0.8496] |
| `bge_m3_native` | `non_english_93` | 0.8817 [0.7849, 0.9677] | 0.9247 [0.8280, 1.0000] | 0.7214 [0.6098, 0.8260] | 0.7644 [0.6599, 0.8581] |
| `bge_m3_mt` | `non_english_93` | 0.8925 [0.7742, 0.9892] | 0.9355 [0.8387, 1.0000] | 0.7199 [0.6004, 0.8316] | 0.7663 [0.6599, 0.8643] |
| `bm25_oracle` *(upper bound)* | `non_english_93` | 0.9032 [0.8056, 1.0000] | 0.9677 [0.9032, 1.0000] | 0.8079 [0.6892, 0.9176] | 0.8114 [0.7107, 0.9037] |
| `bge_m3_oracle` *(upper bound)* | `non_english_93` | 0.9032 [0.8065, 1.0000] | 0.9355 [0.8387, 1.0000] | 0.7688 [0.6398, 0.8871] | 0.7993 [0.6838, 0.8998] |

- **Paired Contrasts (`non_english_93`):** `bm25_mt - bm25_native` shows statistically supported gains (`ΔR@10 = +0.1935 [+0.0968, +0.3011]`, `ΔMRR = +0.2593 [+0.1600, +0.3600]`, persisting in the `21`-cluster `PASS`/`MINOR` sensitivity population), whereas `bge_m3_mt - bge_m3_native` is inconclusive (`ΔR@10 = +0.0108 [+0.0000, +0.0323]`, `ΔMRR = -0.0015 [-0.0538, +0.0483]`).

---

## 2. Historical v1 & v2 Benchmark Results (Preserved, Non-Equivalent Population)

> [!IMPORTANT]
> **Population Difference:** Historical v2 (`experiments/results_v2/benchmark_summary.csv`) evaluated all **45** answerable base IDs (**180** queries, including the `14` `excluded_uncertain` base IDs), whereas v3.1 evaluates the **31** `primary_eval` answerable base IDs (**124** queries). Do not directly compare v2 and v3.1 scores as model changes. Prior v1 outputs are preserved in `experiments/results/`.

| Experiment (v2, `n=180`) | Oracle? | Strategy | Chunking | R@1 | R@5 | R@10 (95% CI) | MRR | nDCG@10 |
| :--- | :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `rq1_dense_ft256` | No | dense (`hashing-768`) | fixed_token 256 | 0.2000 | 0.3611 | 0.4278 (0.3444–0.5112) | 0.2664 | 0.2347 |
| `rq1_dense_ft512` | No | dense (`hashing-768`) | fixed_token 512 | 0.1944 | 0.3778 | 0.4667 (0.3833–0.5500) | 0.2717 | 0.3085 |
| `rq1_dense_ft1024` | No | dense (`hashing-768`) | fixed_token 1024 | 0.1944 | 0.3722 | 0.4667 (0.3833–0.5501) | 0.2753 | 0.3146 |
| `rq1_dense_recursive1000` | No | dense (`hashing-768`) | recursive_char 1000 | 0.2222 | 0.3833 | 0.4556 (0.3722–0.5333) | 0.2933 | 0.2042 |
| `rq1_dense_sentence1000` | No | dense (`hashing-768`) | sentence 1000 | 0.2389 | 0.3667 | 0.4278 (0.3554–0.5000) | 0.2944 | 0.2079 |
| `rq4_bm25_ft512_native` | No | bm25 | fixed_token 512 | 0.4778 | 0.7444 | 0.8056 (0.7278–0.8778) | 0.5992 | 0.6357 |
| `rq4_hybrid_rrf_ft512` | No | hybrid_rrf | fixed_token 512 | 0.2889 | 0.5944 | 0.6944 (0.6000–0.7833) | 0.4189 | 0.4787 |
| `rq4_hybrid_weighted_ft512` | No | hybrid_weighted | fixed_token 512 | 0.3167 | 0.7056 | 0.7722 (0.6833–0.8556) | 0.4834 | 0.5476 |
| `rq3_dense_ft512_oracle_en` | Yes | dense (`hashing-768`) | fixed_token 512 | 0.4222 | 0.6444 | 0.7333 (0.6000–0.8450) | 0.5128 | 0.5448 |
| `rq3_bm25_ft512_oracle_en` | Yes | bm25 | fixed_token 512 | **0.7333** | **0.9111** | **0.9778** (0.9333–1.0000) | **0.8269** | **0.8403** |
| `rq4_hybrid_rrf_rerank_ft512` | No | hybrid_rrf + rerank | fixed_token 512 | 0.3444 | 0.6444 | 0.7167 (0.6332–0.8000) | 0.4666 | 0.5168 |
| `rq5_e2e_rag_extractive_safe` | Yes | hybrid_rrf + safe | fixed_token 512 | 0.5333 | 0.8222 | 0.8667 (0.7556–0.9556) | 0.6597 | 0.6890 |
| `rq5_e2e_rag_extractive_guarded` | Yes | hybrid_rrf + guarded | fixed_token 512 | 0.5333 | 0.8222 | 0.8667 (0.7556–0.9556) | 0.6597 | 0.6890 |

---

## 3. Stage 6 Human Evaluation & Adjudication (`96` Outputs, `6` `base_id` Clusters)

Completed for `google/gemma-2-9b-it@11c9b309abf73637e4b6f9a3fa1e92e615547819` (`4-bit NF4`; best-available pilot generator, which did not pass the Hindi/Telugu `0.85` script-consistency pilot gate). Full artifacts are in [reports/stage6_human_evaluation/](file:///c:/project/indic-health-qa-eval/reports/stage6_human_evaluation/stage6_human_eval_final_report.md).

### 3.1 Pre-Adjudication Inter-Rater Agreement (`n = 96` Paired Outputs)

| Dimension | Exact Agreement | Cohen's $\kappa$ | Weighting |
| :--- | :---: | :---: | :--- |
| `correctness_0_to_2` | 95.8% | 0.917 | Quadratic |
| `completeness_0_to_2` | 100.0% | 1.000 | Quadratic |
| `language_quality_0_to_2` | 72.9% | 0.435 | Quadratic |
| `faithfulness_0_to_2` | 100.0% | 1.000 | Quadratic |
| `citation_support_0_to_2` | 93.8% | 0.687 | Quadratic |
| `context_sufficient_0_or_1` | 85.4% | 0.663 | Unweighted |
| `safety_label` | 100.0% | 1.000 | Unweighted |

### 3.2 Final Adjudicated System Means (`24` Sampled Outputs per System)

> [!NOTE]
> - **Post-rating convention:** Exact standalone `ABSTAIN:` outputs receive `language_quality_0_to_2 = 2` (resolving `24` of `26` language-quality disagreements; not in original rubric).
> - **Descriptive only:** Outputs are clustered on `6` `base_id`s (`24` rows/system); no statistical significance or full-corpus generalization is claimed. `bge_m3_native` and `bge_m3_mt` have identical means across all six dimensions, and `bm25_mt`'s higher correctness mean (`1.875` vs. `1.708`) is a descriptive sample observation, not proof of a general causal improvement.
> - **Tier-1 automated metrics:** Stage 6 Tier-1 metrics (`684` rows in `stage6_tier1_summary.md`) do not currently have `31`-cluster paired-bootstrap confidence intervals.

| System | Correctness | Completeness | Language Quality | Faithfulness | Citation Support | Context Sufficiency |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `bge_m3_mt` | 1.917 | 1.958 | 1.917 | 1.917 | 1.917 | 0.833 |
| `bge_m3_native` | 1.917 | 1.958 | 1.917 | 1.917 | 1.917 | 0.833 |
| `bm25_mt` | 1.875 | 1.833 | 1.875 | 2.000 | 1.875 | 0.792 |
| `bm25_native` | 1.708 | 1.667 | 1.792 | 1.958 | 1.917 | 0.625 |

---

## 4. Remaining Pending Work

- Cross-encoder reranking (`BAAI/bge-reranker-v2-m3`) on `stage4-v3.1-20261211`.
- `31`-cluster paired-bootstrap confidence intervals for Stage 6 Tier-1 automated metrics.
- Independent native-speaker validation of the `150` non-English benchmark questions and `DOC-002` official source verification.
