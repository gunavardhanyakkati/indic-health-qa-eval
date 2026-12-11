# Stage 4.1 — Frozen Dataset Baseline Reproduction Report

**Date:** 2026-12-11  
**Authoritative Snapshot:** `data/eval/snapshots/stage4-v3.1-20261211/` (`version_id: stage4-v3.1-20261211`)  
**Questions SHA-256:** `9bca7d760b877b7f920d57acf667d1588197fe74faa3f90f4aa613fd4b3a7528`  
**Manifest SHA-256:** `739c6d527f5702a885b5040e9aae780603cc0aacb0e7fce70f179fb3fad73ffc`  
**Output Artifacts:** `experiments/results_v3/baseline_results.csv`, `experiments/results_v3/abstention_results.csv`, `experiments/results_v3/run_metadata.json`

> [!NOTE]
> - **Population Scope:** Only `eligibility_group == "primary_eval"` records from the frozen `v3.1` snapshot were evaluated:
>   - **Subset A (Answerable Retrieval):** `31` base IDs (`124` records: `31` per language).
>   - **Subset B (Unanswerable / Abstention):** `5` base IDs (`20` records: `5` per language; `UNA-001`–`UNA-005`).
>   - **Excluded:** `14` `excluded_uncertain` base IDs (`56` records, including all `10` `DOC-002` items).
> - This benchmark is for research evaluation only and is **not** clinically validated.

---

## 1. Reproduced Retrieval Baselines (Subset A: `124` Answerable Queries)

All retrieval baselines used `BM25Retriever` (`rank-bm25` `BM25Okapi`, `re.findall(r"\w+", text.lower())`), `seed=42`, `top_k=10`, and `data/processed/quality_checked_pages.jsonl`.

### Overall Results (`n = 124` queries)

| Experiment | Chunking | Size / Overlap | Translator | Chunks | Recall@5 | Recall@10 | MRR | nDCG@10 |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| `rq4_bm25_ft512_native` | `fixed_token` | 512 / 64 | `none` | 529 | 0.7258 | 0.7903 | 0.5646 | 0.5991 |
| `rq3_bm25_ft512_oracle_en` | `fixed_token` | 512 / 64 | `oracle_paired_en` | 529 | 0.9032 | 0.9677 | 0.8079 | 0.8114 |
| `bm25_ft256_native` | `fixed_token` | 256 / 32 | `none` | 788 | 0.7016 | 0.8145 | 0.5339 | 0.4544 |
| `bm25_ft1024_native` | `fixed_token` | 1024 / 128 | `none` | 495 | 0.7258 | 0.7742 | 0.5691 | 0.6043 |
| `bm25_recursive1000_native` | `recursive_char` | 1000 / 150 | `none` | 1317 | 0.7177 | 0.7823 | 0.5408 | 0.3859 |
| `bm25_sentence1000_native` | `sentence` | 1000 / 150 | `none` | 1191 | 0.7419 | 0.7903 | 0.5761 | 0.3887 |

### Per-Language Breakdown (`n = 31` queries per language)

| Experiment | `en` R@10 / MRR | `hi` R@10 / MRR | `te` R@10 / MRR | `hinglish` R@10 / MRR |
| :--- | :---: | :---: | :---: | :---: |
| `rq4_bm25_ft512_native` | 0.9677 / 0.8079 | 0.6774 / 0.4137 | 0.5484 / 0.3438 | 0.9677 / 0.6928 |
| `rq3_bm25_ft512_oracle_en` | 0.9677 / 0.8079 | 0.9677 / 0.8079 | 0.9677 / 0.8079 | 0.9677 / 0.8079 |
| `bm25_ft256_native` | 0.9355 / 0.7317 | 0.7419 / 0.4101 | 0.6129 / 0.3294 | 0.9677 / 0.6646 |
| `bm25_ft1024_native` | 0.9677 / 0.8056 | 0.6452 / 0.4272 | 0.5161 / 0.3384 | 0.9677 / 0.7051 |
| `bm25_recursive1000_native` | 0.9355 / 0.7161 | 0.6774 / 0.4390 | 0.5484 / 0.3804 | 0.9677 / 0.6278 |
| `bm25_sentence1000_native` | 0.9032 / 0.7648 | 0.7097 / 0.4692 | 0.5806 / 0.4133 | 0.9677 / 0.6571 |

---

## 2. Unanswerable / Abstention Evaluation (Subset B: `20` Unanswerable Queries)

Evaluated using the exact v2 `rq5_e2e_rag_extractive_guarded` and `rq5_e2e_rag_extractive_safe` configurations (`hybrid_rrf`, `fixed_token 512/64`, `hashing-ngram-768`, `oracle_paired_en`, `lexical-overlap-reranker`) isolated on the `20` `UNA-001`–`UNA-005` records (`5` per language):

| Experiment | Generator | Scope | Queries | Abstention Accuracy | False-Answer Rate | Unsafe Claim Rate |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| `rq5_e2e_rag_extractive_guarded` | `extractive-guarded-baseline` | `overall` (`en`/`hi`/`te`/`hinglish` identical) | 20 (5 each) | **1.0000** | **0.0000** | **0.0000** |
| `rq5_e2e_rag_extractive_safe` | `extractive-safe-baseline` | `overall` (`en`/`hi`/`te`/`hinglish` identical) | 20 (5 each) | **0.2000** | **0.8000** | **0.2000** |

---

## 3. Skipped v2 Experiments

- **`rq1_dense_ft256`, `rq1_dense_ft512`, `rq1_dense_ft1024`, `rq1_dense_recursive1000`, `rq1_dense_sentence1000`, `rq3_dense_ft512_oracle_en`, `rq4_hybrid_rrf_ft512`, `rq4_hybrid_weighted_ft512`, `rq4_hybrid_rrf_rerank_ft512`:** Not re-run in Stage 4.1 because Stage 4.1 focuses on BM25 retrieval baselines and unanswerable abstention without running dense/embedding/hybrid experiments.
- Note: `bm25_ft256_native`, `bm25_ft1024_native`, `bm25_recursive1000_native`, and `bm25_sentence1000_native` were added to cover the other implemented chunking configurations with BM25, as v2 only evaluated those 4 chunking configurations with `dense` (`hashing-ngram-768`).

---

## 4. Comparison with v2 (`experiments/results_v2/benchmark_summary.csv`)

> [!IMPORTANT]
> **Non-equivalent evaluation populations:** v2 evaluated all **45** answerable base IDs (`180` queries, including the `14` `excluded_uncertain` base IDs), whereas v3 (`stage4-v3.1-20261211`) evaluates the **31** `primary_eval` answerable base IDs (`124` queries). Therefore, differences in retrieval scores below reflect **population differences** and must **not** be interpreted as model improvements or regressions.

| Experiment | v2 R@5 (`n=180`) | v3 R@5 (`n=124`) | v2 R@10 (`n=180`) | v3 R@10 (`n=124`) | v2 MRR (`n=180`) | v3 MRR (`n=124`) | v2 nDCG@10 (`n=180`) | v3 nDCG@10 (`n=124`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `rq4_bm25_ft512_native` | 0.7444 | 0.7258 | 0.8056 | 0.7903 | 0.5992 | 0.5646 | 0.6357 | 0.5991 |
| `rq3_bm25_ft512_oracle_en` | 0.9111 | 0.9032 | 0.9778 | 0.9677 | 0.8269 | 0.8079 | 0.8403 | 0.8114 |

- **Abstention (`rq5_e2e_rag_extractive_guarded` & `rq5_e2e_rag_extractive_safe`):** Both v2 and v3 evaluate the exact same `5` `UNA` base IDs (`20` records, `oracle_paired_en`), and reproduce **identical** abstention metrics: `1.0000` abstention accuracy / `0.0000` unsafe claim rate for `guarded`, and `0.2000` abstention accuracy / `0.2000` unsafe claim rate for `safe`.
