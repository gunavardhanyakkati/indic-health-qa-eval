# Stage 4.4B — Relevance Definition & Discrepancy Audit

**Date:** 2026-12-11  
**Audited File:** [`neural_per_query_results.csv`](file:///c:/project/indic-health-qa-eval/experiments/colab/stage4_3_input_bundle/stage4_3_neural_dense_revision_pinned_outputs/neural_per_query_results.csv) (`372` rows = `124` queries × `3` models)  
**Source Implementation:** [`src/evaluation/metrics.py`](file:///c:/project/indic-health-qa-eval/src/evaluation/metrics.py) (`is_chunk_relevant`, `recall_at_k`, `mrr_at_k`, `ndcg_at_k`, `score_query_results`)

---

## 1. Root Cause of the 15 Recall@5 and 12 Recall@10 Discrepancies

**Conclusion:** **No bug exists** in `neural_per_query_results.csv` or `src/evaluation/metrics.py`. The `15` Recall@5 and `12` Recall@10 discrepancies arose because the independent check assumed **fractional recall** (`|retrieved_at_K ∩ relevant_chunk_ids| / |relevant_chunk_ids|`), whereas `src/evaluation/metrics.py` implements **binary hit@K** (`1.0` if at least one relevant chunk is in the top-K, `0.0` otherwise).

### Exact Verification Across All `372` Rows

| Reconstruction Method | Recall@5 Mismatches | Recall@10 Mismatches | MRR Mismatches | nDCG@10 Mismatches | `first_relevant_rank` Mismatches |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Actual `metrics.py` definition (binary hit@K)** | **`0 / 372`** | **`0 / 372`** | **`0 / 372`** | **`0 / 372`** | **`0 / 372`** |
| Fractional recall (`\|ret ∩ rel\| / \|rel\|`) | `15 / 372` | `12 / 372` | — | — | — |

- Out of `372` rows, **`60` rows** (`5` multi-chunk `base_id`s × `4` languages × `3` models) have `len(relevant_chunk_ids) > 1`. Whenever `1` relevant chunk is retrieved in top-K (out of `2+` relevant chunks), binary hit@K is `1.0` while fractional recall is `< 1.0`.

---

## 2. Documented Relevance & Metric Definitions

1. **Page-Level Relevance (`is_chunk_relevant`, lines 14–26):**
   - A chunk `c` is relevant to an answerable question `q` iff `c["doc_id"] == q["doc_id"]` and `set(c["source_page_numbers"]) & set(q["evidence_pages"])` is non-empty.
   - Because the `529` `fixed_token` (`512/64`) chunks are fixed, `relevant_chunk_ids` in `neural_per_query_results.csv` is the exact, complete set of corpus chunks satisfying `is_chunk_relevant(c, q)`.
2. **Recall@K (`recall_at_k`, lines 29–30):**
   - Defined as `1.0 if any(relevances[:k]) else 0.0` (binary hit@K; per-query denominator = `1`, averaged over `N` queries).
3. **MRR (`mrr_at_k`, lines 33–38):**
   - Reciprocal rank `1 / rank` of the first relevant chunk within `top_k=10` (`0.0` if none).
4. **nDCG@10 (`ndcg_at_k`, lines 41–64):**
   - Binary-relevance DCG@10 normalized by corpus-level IDCG@10 with `n_ideal = min(10, len(relevant_chunk_ids))`.
