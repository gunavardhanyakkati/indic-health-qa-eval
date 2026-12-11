# Research Validity Audit — `indic-health-qa-eval`

**Audit Date:** 2026-12-11  
**Scope:** End-to-end methodological, statistical, dataset, retrieval, translation, and safety audit of `indic-health-qa-eval`.

---

## 1. Executive Summary

| Area | Finding | Resolution / Status |
| :--- | :--- | :--- |
| **Oracle Translation** | `OracleEnglishTranslator` looks up paired English questions by `base_id`. It is a theoretical ceiling, not real MT. | Renamed provider to `oracle_paired_en_upper_bound`; added `is_oracle_upper_bound` flag in `benchmark_summary.csv`; added `CachedTranslator` + separate `translation_latency_ms` / `translation_cost_usd` logging. Real API MT remains **pending** (no API keys in `.env`). |
| **Neural Multilingual Embeddings** | Local environment is CPU-only without `torch` or `sentence-transformers`. `hashing-ngram-768` is a non-neural baseline. | Verified E5 prefixing (`query: ` / `passage: `), L2 normalization, and `bge-m3` / `mpnet` / `bge-reranker-v2-m3` configs in `configs/experiments_colab.yaml`. Added `set_global_seed()`. GPU runs remain **pending Colab execution**. |
| **Dataset Quality & Human Validation** | 200 records (50 `base_id`s × 4 languages) pass structural & verbatim evidence checks; 0 `manual_review`/`critical_review`/`empty` pages used. | Added `scripts/review_dataset.py` (grouped 4-language export + `review_log.jsonl`), near-duplicate checks (0 found), and page-quality enforcement. All records remain `pending_human_validation`. |
| **Retrieval Evaluation** | Audit found: (a) `bm25.py` tie-breaking used unstable `argsort`; (b) no duplicate `chunk_id` guard; (c) `ndcg_at_k` normalized `IDCG@10` by retrieved ones rather than corpus relevant count. | Fixed `np.argsort(-scores, kind="stable")`, added duplicate `chunk_id` `ValueError` guards, and added corpus-level `total_relevant` to `ndcg_at_k`. Preserved v1 (`experiments/results/`) and generated v2 (`experiments/results_v2/`). |
| **RAG Safety** | `extractive-safe-baseline` had `0.20` unsafe-claim rate and `0.20` abstention accuracy on 20 unanswerable queries. | Preserved v1 result honestly; added `GuardedExtractiveGenerator` (`extractive-guarded-baseline`) with false-premise, out-of-scope, ambiguity, and content-coverage checks (`Abstention Acc = 1.00`, `Unsafe Claim Rate = 0.00` on the 20-query unanswerable set, strictly a heuristic research baseline). |
| **Source Provenance** | `DOC-002` (June 2026 candidate) is Studocu-labelled and unverified against an official government source. | Preserved caveat across `dataset_metadata.json`, `project_status.md`, `methodology.md`, and `README.md`. |

---

## 2. Detailed Audit Findings

### 2.1 Oracle vs. Real Translation
- `OracleEnglishTranslator` (`src/translation/translator.py`) returns `self._en_by_base[base_id]`. Any metric reported under `oracle_paired_en` reflects **error-free English query equivalence**, not machine translation quality.
- `OpenAICompatibleTranslator` + `CachedTranslator` are implemented and unit-tested with mocked HTTP responses (`tests/test_translation_and_reranker.py`), but real API translation was **not** executed because `TRANSLATION_API_KEY` and `LLM_API_KEY` are unset.

### 2.2 Retrieval Metric Versioning (`v1` vs. `v2`)
- **v1 (`experiments/results/`)**: Preserved unmodified. `nDCG@10` used `sorted(rels[:10], reverse=True)` for IDCG, which overstated `nDCG@10` on fine-grained chunkers (`recursive_char 1000`, `sentence 1000`) when a relevant page spanned multiple chunks.
- **v2 (`experiments/results_v2/`)**: Uses `total_relevant` (exact count of corpus chunks overlapping `(doc_id, evidence_pages)`) for `IDCG@10`, deterministic BM25 tie-breaking (`kind="stable"`), and separate `translation_latency_ms` / `retrieval_latency_ms` / `generation_latency_ms`.
- **Page-level relevance proxy**: Relevance is judged at `(doc_id, evidence_pages)` overlap. Multi-page chunks (`cross_page=True`) and single-page chunks that do not contain the exact answer sentence can slightly overestimate passage-level recall; this is a documented limitation of page-level gold annotations.

### 2.3 Safety & Clinical Framing
- Neither `extractive-safe-baseline` nor `extractive-guarded-baseline` is clinically validated or safe for medical deployment. `GuardedExtractiveGenerator` uses English-centric lexical/regex safeguards evaluated under `oracle_paired_en` translation; multilingual safety without translation requires a multilingual LLM/verifier.
