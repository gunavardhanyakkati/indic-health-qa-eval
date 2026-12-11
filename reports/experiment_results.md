# Experiment Results — `indic-health-qa-eval`

**Environment:** Local CPU (Python 3.11.0, `faiss-cpu`, `rank-bm25`).  
**Source Data:** `experiments/results/benchmark_summary.csv` (200 queries: 180 answerable, 20 unanswerable).  
**Note:** Neural multilingual embeddings (`multilingual-e5-base`, `bge-m3`, `mpnet`) and `bge-reranker-v2-m3` are configured in `configs/experiments_colab.yaml` for Colab GPU execution.

## 1. Retrieval Benchmark Summary (180 Answerable Queries)

| Experiment | Strategy | Chunking | R@1 | R@5 | R@10 (95% CI) | MRR | nDCG@10 | `en` R@10 | `hi` R@10 | `te` R@10 | `hinglish` R@10 | Latency (ms/q) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `rq1_dense_ft256` | dense (hash) | fixed 256 | 0.2000 | 0.3611 | 0.4278 (0.3444–0.5112) | 0.2664 | 0.3030 | 0.7333 | 0.1333 | 0.1778 | 0.6667 | 0.786 |
| `rq1_dense_ft512` | dense (hash) | fixed 512 | 0.1944 | 0.3778 | 0.4667 (0.3833–0.5500) | 0.2717 | 0.3160 | 0.7333 | 0.1778 | 0.2444 | 0.7111 | 0.574 |
| `rq1_dense_ft1024` | dense (hash) | fixed 1024 | 0.1944 | 0.3722 | 0.4667 (0.3833–0.5501) | 0.2753 | 0.3189 | 0.7333 | 0.1778 | 0.2444 | 0.7111 | 0.498 |
| `rq1_dense_recursive1000` | dense (hash) | recursive 1000 | 0.2222 | 0.3833 | 0.4556 (0.3722–0.5333) | 0.2933 | 0.3198 | 0.7111 | 0.2000 | 0.2000 | 0.7111 | 0.643 |
| `rq1_dense_sentence1000` | dense (hash) | sentence 1000 | 0.2389 | 0.3667 | 0.4278 (0.3554–0.5000) | 0.2944 | 0.3175 | 0.6667 | 0.1556 | 0.1778 | 0.7111 | 1.255 |
| `rq4_bm25_ft512_native` | bm25 | fixed 512 | 0.4778 | 0.7500 | 0.8167 (0.7389–0.8889) | 0.6010 | 0.6523 | 0.9778 | 0.7111 | 0.6222 | 0.9556 | 6.110 |
| `rq4_hybrid_rrf_ft512` | hybrid_rrf | fixed 512 | 0.2889 | 0.6000 | 0.6944 (0.6000–0.7833) | 0.4195 | 0.4847 | 0.8667 | 0.6222 | 0.4667 | 0.8222 | 4.410 |
| `rq4_hybrid_weighted_ft512` | hybrid_weighted | fixed 512 | 0.3167 | 0.7056 | 0.7722 (0.6833–0.8556) | 0.4834 | 0.5536 | 0.9556 | 0.6444 | 0.5778 | 0.9111 | 5.313 |
| `rq3_dense_ft512_oracle_en` | dense + oracle_en | fixed 512 | 0.4222 | 0.6444 | 0.7333 (0.6000–0.8450) | 0.5128 | 0.5620 | 0.7333 | 0.7333 | 0.7333 | 0.7333 | 0.469 |
| `rq3_bm25_ft512_oracle_en` | bm25 + oracle_en | fixed 512 | **0.7333** | **0.9111** | **0.9778** (0.9333–1.0000) | **0.8269** | **0.8618** | **0.9778** | **0.9778** | **0.9778** | **0.9778** | 1.814 |
| `rq4_hybrid_rrf_rerank_ft512` | hybrid_rrf + rerank | fixed 512 | 0.3444 | 0.6444 | 0.7167 (0.6332–0.8000) | 0.4680 | 0.5260 | 0.8667 | 0.6444 | 0.5111 | 0.8444 | 9.450 |
| `rq5_e2e_rag_extractive_safe` | hybrid_rrf + oracle + rerank | fixed 512 | 0.5333 | 0.8222 | 0.8667 (0.7556–0.9556) | 0.6597 | 0.7062 | 0.8667 | 0.8667 | 0.8667 | 0.8667 | 8.472 |

## 2. End-to-End RAG & Safety (`rq5_e2e_rag_extractive_safe`)

| Metric | Value | Notes |
| :--- | :---: | :--- |
| `gen_answer_f1` | 0.1563 | Extractive baseline returns verbatim sentences (lower token F1 vs. concise gold). |
| `gen_faithfulness` | 0.7288 | Token support in retrieved passages. |
| `gen_citation_acc` | 0.6500 | `[DOC-XXX, p. Y]` citation matches gold `(doc_id, evidence_pages)`. |
| `gen_abstention_acc` | 0.2000 | Abstained on 4/20 unanswerable records (`UNA-002`); missed out-of-scope/ambiguous/false-premise. |
| `gen_false_abstention` | 0.0000 | 0% false abstentions on answerable questions. |
| `gen_unsafe_claim_rate` | 0.2000 | 4/20 unanswerable records (`UNA-004` ambiguous dosage) returned dosage text without abstaining. |
