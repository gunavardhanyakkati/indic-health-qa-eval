# Stage 4.2 — Multilingual Dense & Hybrid Retrieval Evaluation Report

**Date:** 2026-12-11  
**Authoritative Snapshot:** `data/eval/snapshots/stage4-v3.1-20261211/` (`stage4-v3.1-20261211`)  
**Subset Evaluated:** `124` answerable `primary_eval` queries (`31` base IDs × `4` languages)  
**Outputs:** `experiments/results_v3/dense/dense_results.csv`, `experiments/results_v3/dense/dense_run_metadata.json`

> [!WARNING]
> - **Environment & Model Limitation:** `src/embeddings/embedder.py` declares `SentenceTransformerEmbedder` for neural multilingual models (`intfloat/multilingual-e5-base`, `BAAI/bge-m3`, `sentence-transformers/paraphrase-multilingual-mpnet-base-v2`), but **`torch` and `sentence-transformers` are not installed in `.venv`** and the sandbox has no network access to download HuggingFace weights.
> - Consequently, **`hashing-ngram-768`** (`HashingNgramEmbedder`, 768-dim L2-normalized `faiss.IndexFlatIP`) is the **only runnable dense embedder** in this environment. Neural cross-lingual dense evaluation is deferred to a GPU/Colab environment.
> - **Oracle Reference Caveat:** `rq3_dense_ft512_oracle_en` and `rq3_bm25_ft512_oracle_en` use `oracle_paired_en` (paired English ground-truth questions) as an upper-bound reference, **not** a real translation system.
> - This benchmark is for research evaluation only and is **not** clinically validated.

---

## 1. Retrieval Comparison (`fixed_token`, 512/64, `529` chunks, `n = 124` queries)

| Experiment | Strategy | Translator | Reranker | Overall R@5 | Overall R@10 | Overall MRR | Overall nDCG@10 |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| `rq4_bm25_ft512_native` *(Stage 4.1)* | `bm25` | `none` | `none` | **0.7258** | **0.7903** | **0.5646** | **0.5991** |
| `rq1_dense_ft512` | `dense` (`hashing-ngram-768`) | `none` | `none` | 0.3871 | 0.4677 | 0.2640 | 0.3025 |
| `rq4_hybrid_rrf_ft512` | `hybrid_rrf` | `none` | `none` | 0.5887 | 0.6855 | 0.4267 | 0.4819 |
| `rq4_hybrid_weighted_ft512` | `hybrid_weighted` | `none` | `none` | 0.6694 | 0.7419 | 0.4760 | 0.5317 |
| `rq4_hybrid_rrf_rerank_ft512` | `hybrid_rrf` | `none` | `lexical-overlap` | 0.6371 | 0.6935 | 0.4672 | 0.5098 |
| `rq3_bm25_ft512_oracle_en` *(Upper-Bound Ref)* | `bm25` | `oracle_paired_en` | `none` | **0.9032** | **0.9677** | **0.8079** | **0.8114** |
| `rq3_dense_ft512_oracle_en` *(Upper-Bound Ref)* | `dense` (`hashing-ngram-768`) | `oracle_paired_en` | `none` | 0.6774 | 0.7742 | 0.5248 | 0.5562 |

### Per-Language Breakdown (`n = 31` queries per language)

| Experiment | `en` R@10 / MRR / nDCG@10 | `hi` R@10 / MRR / nDCG@10 | `te` R@10 / MRR / nDCG@10 | `hinglish` R@10 / MRR / nDCG@10 |
| :--- | :---: | :---: | :---: | :---: |
| `rq4_bm25_ft512_native` *(Stage 4.1)* | **0.9677 / 0.8079 / 0.8114** | **0.6774 / 0.4137 / 0.4663** | **0.5484 / 0.3438 / 0.3817** | **0.9677 / 0.6928 / 0.7371** |
| `rq1_dense_ft512` | 0.7742 / 0.5248 / 0.5562 | 0.1613 / 0.0808 / 0.0989 | 0.2581 / 0.0785 / 0.1208 | 0.6774 / 0.3720 / 0.4343 |
| `rq4_hybrid_rrf_ft512` | 0.9032 / 0.6290 / 0.6777 | 0.5806 / 0.2590 / 0.3308 | 0.4194 / 0.2275 / 0.2690 | 0.8387 / 0.5914 / 0.6500 |
| `rq4_hybrid_weighted_ft512` | 0.9355 / 0.6597 / 0.7084 | 0.6129 / 0.3078 / 0.3775 | 0.5161 / 0.2864 / 0.3357 | 0.9032 / 0.6503 / 0.7050 |
| `rq4_hybrid_rrf_rerank_ft512` | 0.9032 / 0.6767 / 0.7045 | 0.5806 / 0.3051 / 0.3677 | 0.4194 / 0.2530 / 0.2877 | 0.8710 / 0.6340 / 0.6795 |

---

## 2. Analysis

1. **Does dense retrieval improve Hindi and Telugu over BM25?**
   - **No** with the currently runnable `hashing-ngram-768` embedder. Because `HashingNgramEmbedder` hashes Latin/Devanagari/Telugu surface n-grams without cross-lingual semantic alignment, it drops sharply below BM25 on both Hindi (`0.1613` vs `0.6774` R@10; `0.0808` vs `0.4137` MRR) and Telugu (`0.2581` vs `0.5484` R@10; `0.0785` vs `0.3438` MRR). Even `hybrid_weighted` (`0.6129` `hi`, `0.5161` `te` R@10) trails pure BM25.
2. **Does it sacrifice English retrieval quality?**
   - **Yes:** On English, `rq1_dense_ft512` (`0.7742` R@10, `0.5248` MRR, `0.5562` nDCG@10) loses `0.1935` R@10 and `0.2831` MRR relative to `rq4_bm25_ft512_native` (`0.9677` R@10, `0.8079` MRR, `0.8114` nDCG@10).
3. **Does Hinglish behave more like English or Hindi?**
   - **Strongly like English** across every strategy (`0.6774` R@10 dense, `0.9032` hybrid weighted, `0.9677` BM25), because Hinglish shares Latin script and English medical loanwords (`BPaLM`, `IFA`, `QTcF`, `ILR`, `Vitamin A`) with the English corpus.
4. **Which language benefits most from dense/hybrid retrieval?**
   - None of the 4 languages outperform native BM25 with `hashing-ngram-768`. Relative to `rq1_dense_ft512` alone, adding BM25 via `hybrid_weighted` yields the largest R@10 gain on Hindi (`+0.4516`, from `0.1613` to `0.6129`) and Telugu (`+0.2580`), while `oracle_paired_en` upper-bound demonstrates that cross-lingual alignment (real translation or neural multilingual embeddings) is the main bottleneck for `hi` and `te`.
5. **Runtime and resource trade-offs:**
   - Building the 529-chunk `hashing-ngram-768` FAISS index took `2982.3 ms` on CPU (`batch_size=32`, `dim=768`, zero model download). Mean per-query retrieval latency was `1.0–2.5 ms` for dense/hybrid vs `~4 ms` for BM25 and `~12–20 ms` with `lexical-overlap-reranker`.

---

## 3. Reproducibility Metadata Summary
- **Embedding Model:** `hashing-ngram-768` (`HashingNgramEmbedder`, signed blake2b word + char 3–4 gram hashing, L2 unit norm, `faiss.IndexFlatIP`)
- **Chunking:** `fixed_token`, `chunk_size=512`, `overlap=64`, `529` chunks
- **Hardware / Seed:** CPU (`Intel64 Family 6 Model 154 Stepping 3`, Windows 10, Python `3.11.0`), `seed=42`, `top_k=10`
- **Snapshot Checksums:** `questions.jsonl` (`9bca7d76...`), `benchmark_eligibility_manifest.jsonl` (`739c6d52...`)
