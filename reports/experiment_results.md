# Experiment Results — `indic-health-qa-eval`

**Environment:** Local CPU (Python 3.11.0, `faiss-cpu`, `rank-bm25`, `seed=42`).  
**Source Data:** `experiments/results_v2/benchmark_summary.csv` (reproducible via `scripts/generate_reports.py`). Prior v1 outputs are preserved in `experiments/results/`.  
**Pending Runs:** Colab GPU neural runs (`intfloat/multilingual-e5-base`, `BAAI/bge-m3`, `paraphrase-multilingual-mpnet-base-v2`, `BAAI/bge-reranker-v2-m3`) in `configs/experiments_colab.yaml` and API-backed MT runs (`OpenAICompatibleTranslator`) are **pending** GPU/API availability.

## 1. Retrieval Benchmark Summary (v2, 180 Answerable Queries)

`nDCG@10` in v2 normalizes `IDCG@10` by the exact corpus-level count of chunks overlapping `(doc_id, evidence_pages)`. Rows marked **Yes (upper bound)** use `OracleEnglishTranslator` (paired English lookup by `base_id`), NOT real machine translation.

| Experiment | Oracle? | Strategy | Chunking | R@1 | R@5 | R@10 (95% CI) | MRR | nDCG@10 | `en` R@10 | `hi` R@10 | `te` R@10 | `hinglish` R@10 | Ret. ms/q |
| :--- | :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `rq1_dense_ft256` | No | dense | fixed_token 256 | 0.2000 | 0.3611 | 0.4278 (0.3444–0.5112) | 0.2664 | 0.2347 | 0.7333 | 0.1333 | 0.1778 | 0.6667 | 0.594 |
| `rq1_dense_ft512` | No | dense | fixed_token 512 | 0.1944 | 0.3778 | 0.4667 (0.3833–0.5500) | 0.2717 | 0.3085 | 0.7333 | 0.1778 | 0.2444 | 0.7111 | 0.524 |
| `rq1_dense_ft1024` | No | dense | fixed_token 1024 | 0.1944 | 0.3722 | 0.4667 (0.3833–0.5501) | 0.2753 | 0.3146 | 0.7333 | 0.1778 | 0.2444 | 0.7111 | 0.518 |
| `rq1_dense_recursive1000` | No | dense | recursive_char 1000 | 0.2222 | 0.3833 | 0.4556 (0.3722–0.5333) | 0.2933 | 0.2042 | 0.7111 | 0.2000 | 0.2000 | 0.7111 | 1.103 |
| `rq1_dense_sentence1000` | No | dense | sentence 1000 | 0.2389 | 0.3667 | 0.4278 (0.3554–0.5000) | 0.2944 | 0.2079 | 0.6667 | 0.1556 | 0.1778 | 0.7111 | 0.598 |
| `rq4_bm25_ft512_native` | No | bm25 | fixed_token 512 | 0.4778 | 0.7444 | 0.8056 (0.7278–0.8778) | 0.5992 | 0.6357 | 0.9778 | 0.6889 | 0.6000 | 0.9556 | 2.851 |
| `rq4_hybrid_rrf_ft512` | No | hybrid_rrf | fixed_token 512 | 0.2889 | 0.5944 | 0.6944 (0.6000–0.7833) | 0.4189 | 0.4787 | 0.8667 | 0.6222 | 0.4667 | 0.8222 | 3.321 |
| `rq4_hybrid_weighted_ft512` | No | hybrid_weighted | fixed_token 512 | 0.3167 | 0.7056 | 0.7722 (0.6833–0.8556) | 0.4834 | 0.5476 | 0.9556 | 0.6444 | 0.5778 | 0.9111 | 3.737 |
| `rq3_dense_ft512_oracle_en` | Yes (upper bound) | dense | fixed_token 512 | 0.4222 | 0.6444 | 0.7333 (0.6000–0.8450) | 0.5128 | 0.5448 | 0.7333 | 0.7333 | 0.7333 | 0.7333 | 0.471 |
| `rq3_bm25_ft512_oracle_en` | Yes (upper bound) | bm25 | fixed_token 512 | **0.7333** | **0.9111** | **0.9778** (0.9333–1.0000) | **0.8269** | **0.8403** | **0.9778** | **0.9778** | **0.9778** | **0.9778** | 1.812 |
| `rq4_hybrid_rrf_rerank_ft512` | No | hybrid_rrf | fixed_token 512 | 0.3444 | 0.6444 | 0.7167 (0.6332–0.8000) | 0.4666 | 0.5168 | 0.8667 | 0.6444 | 0.5111 | 0.8444 | 8.207 |
| `rq5_e2e_rag_extractive_safe` | Yes (upper bound) | hybrid_rrf | fixed_token 512 | 0.5333 | 0.8222 | 0.8667 (0.7556–0.9556) | 0.6597 | 0.6890 | 0.8667 | 0.8667 | 0.8667 | 0.8667 | 8.353 |
| `rq5_e2e_rag_extractive_guarded` | Yes (upper bound) | hybrid_rrf | fixed_token 512 | 0.5333 | 0.8222 | 0.8667 (0.7556–0.9556) | 0.6597 | 0.6890 | 0.8667 | 0.8667 | 0.8667 | 0.8667 | 8.561 |

## 2. End-to-End RAG & Safety (v2, 200 Queries: 180 Answerable + 20 Unanswerable)

Both generation runs use `oracle_paired_en` query lookup (upper bound) and heuristic extractive baselines (NOT clinically validated).

| Experiment | Generator | Oracle? | Answer F1 | Faithfulness | Citation Acc | Abstention Acc | False Abstention | Unsafe Claim Rate |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `rq5_e2e_rag_extractive_safe` | `extractive-safe-baseline` | Yes | 0.1512 | 0.7423 | 0.6667 | 0.2000 | 0.0000 | 0.2000 |
| `rq5_e2e_rag_extractive_guarded` | `extractive-guarded-baseline` | Yes | 0.1512 | 0.7423 | 0.6667 | 1.0000 | 0.0000 | 0.0000 |
