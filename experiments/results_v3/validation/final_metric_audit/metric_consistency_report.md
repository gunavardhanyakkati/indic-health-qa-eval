# Stage 4.4B — Metric Consistency & BM25 Export Report

**Date:** 2026-12-11  
**BM25 Per-Query Export:** [`bm25_per_query_results.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/validation/final_metric_audit/bm25_per_query_results.csv)  
**Neural Per-Query Input:** [`neural_per_query_results.csv`](file:///c:/project/indic-health-qa-eval/experiments/colab/stage4_3_input_bundle/stage4_3_neural_dense_revision_pinned_outputs/neural_per_query_results.csv)

---

## 1. BM25 Per-Query Export Verification

Generated using `BM25Retriever` (`src/retrieval/bm25.py`) on the frozen `stage4-v3.1-20261211` snapshot and `529` `fixed_token` (`512/64`) chunks from `quality_checked_pages.jsonl`:

- **Row Count & Coverage:** `124` unique `query_id`s (`31` `en`, `31` `hi`, `31` `te`, `31` `hinglish`), `0` duplicates, `0` missing IDs.
- **Stage 4.1 Baseline Parity (`experiments/results_v3/baseline_results.csv`, `rq4_bm25_ft512_native`):** **PASS (`0.0000` delta across all scopes & metrics)**

| Scope (`n`) | R@5 | R@10 | MRR | nDCG@10 | Matches Stage 4.1 CSV? |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `overall` (`124`) | `0.7258` | `0.7903` | `0.5646` | `0.5991` | **PASS** |
| `en` (`31`) | `0.9032` | `0.9677` | `0.8079` | `0.8114` | **PASS** |
| `hi` (`31`) | `0.6129` | `0.6774` | `0.4137` | `0.4663` | **PASS** |
| `te` (`31`) | `0.4839` | `0.5484` | `0.3438` | `0.3817` | **PASS** |
| `hinglish` (`31`) | `0.9032` | `0.9677` | `0.6928` | `0.7371` | **PASS** |

---

## 2. Neural Revision-Pinned vs. Original Stage 4.3 Parity

Compared [`stage4_3_neural_dense_revision_pinned_outputs/neural_dense_results.csv`](file:///c:/project/indic-health-qa-eval/experiments/colab/stage4_3_input_bundle/stage4_3_neural_dense_revision_pinned_outputs/neural_dense_results.csv) against [`stage4_3_neural_dense_outputs/neural_dense_results.csv`](file:///c:/project/indic-health-qa-eval/experiments/colab/stage4_3_input_bundle/stage4_3_neural_dense_outputs/neural_dense_results.csv):

- **Max Absolute Delta Across All `15` `(model, scope)` Rows × `4` Metrics (`60` values):** **`0.0000`** (**EXACT MATCH**).
- **Pinned HuggingFace Commit SHAs:**
  - `intfloat/multilingual-e5-base`: `d128750597153bb5987e10b1c3493a34e5a4502a`
  - `BAAI/bge-m3`: `5617a9f61b028005a4858fdac845db406aefb181`
  - `sentence-transformers/paraphrase-multilingual-mpnet-base-v2`: `4328cf26390c98c5e3c738b4460a05b95f4911f5`

---

## 3. Readiness for Paired Bootstrap Analysis

Both `bm25_per_query_results.csv` (`124` rows) and `neural_per_query_results.csv` (`372` rows = `124` × `3` models) are verified, aligned on `query_id` and `base_id`, and ready for Stage 4.4 paired bootstrap resampling (`5,000+` replicates grouped by `base_id`) and BGE-M3 error analysis.
