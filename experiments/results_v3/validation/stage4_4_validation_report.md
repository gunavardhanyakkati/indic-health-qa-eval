# Stage 4.4 — Neural Retrieval Results Audit & Statistical Validation Report

**Date:** 2026-12-11  
**Target Results:** [`experiments/colab/stage4_3_input_bundle/stage4_3_neural_dense_outputs/`](file:///c:/project/indic-health-qa-eval/experiments/colab/stage4_3_input_bundle/stage4_3_neural_dense_outputs/stage4_3_neural_dense_report.md)  
**Validation Directory:** `experiments/results_v3/validation/`  
**Disclaimer:** This benchmark is for research evaluation only and is **not** clinically validated.

---

## Executive Summary

1. **Step 1 (Evaluation Correctness Audit): PASS** — Static code, dataset, leakage, and metric-aggregation audits confirm Stage 4.3 evaluated the exact `124` answerable `primary_eval` queries against the `529` English corpus chunks with consistent L2 normalization, `base_id` relevance mapping, and no query-embedding cross-language reuse. The identical `R@5 = 0.9032` (`28/31`) and `R@10 = 0.9355` (`29/31`) across `en`, `hi`, and `te` for `BAAI/bge-m3` reflects discrete `1/31` hit-count quantization while `MRR` and `nDCG@10` differ across all three languages.
2. **Step 2 (Model Reproducibility): LIMITATION RECORDED** — `neural_dense_run_metadata.json` recorded `"revision": null` for all three models because `auto_model.config._commit_hash` returned `None` under `transformers 5.24.1` / `sentence-transformers 5.7.0`. Exact HuggingFace commit hashes cannot be recovered offline.
3. **Steps 3 & 4 (Paired Bootstrap & BGE-M3 Error Analysis): BLOCKED FOR NEURAL MODELS** — `stage4_3_neural_dense_outputs.zip` saved only aggregated metrics (`neural_dense_results.csv`), not per-query outputs. Because `.venv` lacks `torch`/`transformers`/`sentence-transformers` and the sandbox has no network access to download HuggingFace weights, neural per-query scores could not be regenerated locally. Stage 4.1 BM25 (`rq4_bm25_ft512_native`) per-query results (`124` rows) were reproduced and verified in [`per_query_results.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/validation/per_query_results.csv).

---

## Step 1: Audit of Evaluation Correctness

Inspected [`notebooks/stage4_3_neural_dense.ipynb`](file:///c:/project/indic-health-qa-eval/notebooks/stage4_3_neural_dense.ipynb), frozen `stage4-v3.1-20261211` snapshot, [`src/embeddings/embedder.py`](file:///c:/project/indic-health-qa-eval/src/embeddings/embedder.py), [`src/retrieval/dense.py`](file:///c:/project/indic-health-qa-eval/src/retrieval/dense.py), and [`src/evaluation/metrics.py`](file:///c:/project/indic-health-qa-eval/src/evaluation/metrics.py):

| Audit Check | Status | Verification Evidence |
| :--- | :---: | :--- |
| Native-language query embeddings | **PASS** | Cell 4 calls `retriever.retrieve(q["question"], top_k=TOP_K)` directly on each `q` in `ans_subset` (`31` each for `en`, `hi`, `te`, `hinglish`). |
| English corpus chunk embeddings | **PASS** | Cell 3 chunks `quality_checked_pages.jsonl` (`sha256=067a0813cbdc...`) into `529` chunks; `DenseFaissRetriever.build` encodes `c["chunk_text"]`. |
| L2 normalization & IP similarity | **PASS** | `SentenceTransformerEmbedder` sets `normalize_embeddings=True`; `DenseFaissRetriever` additionally applies `l2_normalize` to both passages and queries before `faiss.IndexFlatIP`. |
| Query / gold-answer leakage check | **PASS** | Programmatic substring check across all `124` queries found `0` `gold_answer` leaks and `1` expected FAQ-heading match (`IMM-012-en` on `DOC-003` page `213`, which is natural source PDF text). |
| Relevance mapping (`base_id`, `doc_id`, `evidence_pages`) | **PASS** | `rel_count_by_base` maps `base_id` using `is_chunk_relevant(c, q)`; `0` `doc_id`/`evidence_pages` mismatches exist across language variants. |
| Shared `529` chunks & no cross-language vector reuse | **PASS** | `chunks` is built once in Cell 3; `retrieve(q["question"])` encodes each query independently without `base_id` caching. |
| Metric aggregation parity | **PASS** | Uses `score_query_results` and `aggregate_metrics` from `src.evaluation.metrics`, matching Stage 4.1 (`rq4_bm25_ft512_native` reproduced locally to 4 decimal places: `R@5=0.7258`, `R@10=0.7903`, `MRR=0.5646`, `nDCG@10=0.5991`). |

### Investigation of Identical BGE-M3 Recall@5 and Recall@10 Across `en`, `hi`, `te`

- In `neural_dense_results.csv`, `BAAI/bge-m3` reports `R@5 = 0.9032` and `R@10 = 0.9355` for `en`, `hi`, and `te` (`n = 31` queries each).
- Because `28 / 31 = 0.9032258...` (`0.9032`) and `29 / 31 = 0.9354838...` (`0.9355`), identical Recall@5 and Recall@10 occur whenever a model retrieves at least one relevant chunk in the top 5 for `28` queries and in the top 10 for `29` queries in each language.
- Crucially, **MRR and nDCG@10 differ across all three languages** (`en`: MRR `0.7688`, nDCG@10 `0.7993`; `hi`: MRR `0.7137`, nDCG@10 `0.7663`; `te`: MRR `0.7097`, nDCG@10 `0.7641`), confirming that distinct per-language rankings were computed rather than duplicated query embeddings.
- **Limitation:** Exact per-query retrieval rankings could not be inspected because per-query outputs were not saved by the Colab run.

---

## Step 2: Model Reproducibility

From [`neural_dense_run_metadata.json`](file:///c:/project/indic-health-qa-eval/experiments/colab/stage4_3_input_bundle/stage4_3_neural_dense_outputs/neural_dense_run_metadata.json):

| Model | Dimension | Recorded `revision` | Environment |
| :--- | :---: | :---: | :--- |
| `intfloat/multilingual-e5-base` | `768` | `null` (`unknown` in CSV) | `torch 2.14.1+cu130`, `transformers 5.24.1`, `sentence-transformers 5.7.0`, `faiss 1.16.1` |
| `BAAI/bge-m3` | `1024` | `null` (`unknown` in CSV) | Same |
| `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` | `768` | `null` (`unknown` in CSV) | Same |

- **Limitation:** `auto_model.config._commit_hash` returned `None` in `transformers 5.24.1` / `sentence-transformers 5.7.0`, and this offline sandbox has no HuggingFace Hub access to query or recover the exact model commit hashes post hoc.

---

## Step 3 & Step 4: Paired Statistical Analysis & Error Analysis (Blocked)

- **Why Blocked:** `stage4_3_neural_dense_outputs.zip` did not save per-query metrics or top-k hits, and `.venv` lacks `torch`, `transformers`, and `sentence-transformers` with no network access to download model weights.
- **Generated Artifacts:**
  - [`per_query_results.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/validation/per_query_results.csv): `124` verified per-query rows for Stage 4.1 BM25 (`rq4_bm25_ft512_native`).
  - [`bootstrap_comparisons.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/validation/bootstrap_comparisons.csv): `45` structured comparison rows (`3` model pairs × `5` scopes × `3` metrics, `5,000` bootstrap replicates, `31` `base_id` clusters) marked `BLOCKED_MISSING_NEURAL_PER_QUERY_OUTPUTS` (no fabricated numbers).
  - [`bge_error_analysis.md`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/validation/bge_error_analysis.md): Documents the block and lists the `26` verified BM25 R@10 failure queries (`1` `en`, `10` `hi`, `14` `te`, `1` `hinglish`).

---

## Remediation to Unblock Steps 2–4

1. In Colab (with `stage4_3_input_bundle`), add per-query CSV logging (saving `question_id`, `base_id`, `question_language`, `recall_at_5`, `recall_at_10`, `mrr`, `ndcg_at_10`, `first_relevant_rank`, `top1_chunk_id`, `top10_chunk_ids`) and HuggingFace `huggingface_hub.model_info(model_name).sha` revision logging to `stage4_3_neural_dense.ipynb`.
2. Export the resulting `neural_per_query_results.csv` back to `experiments/results_v3/validation/`.
3. Run `5,000`-replicate `base_id`-grouped paired bootstrap resampling against `rq4_bm25_ft512_native` and complete the BGE-M3 chunk-level error analysis.
