# Project Status — `indic-health-qa-eval`

**Updated:** 2026-12-11  
**Active Benchmark Snapshot:** `data/eval/snapshots/stage4-v3.1-20261211/`  
**Python Environment:** `.venv\Scripts\python.exe` (Python 3.11.0, `32` passing tests)

> **Disclaimer:** This benchmark is for research evaluation only and is **not** clinically validated.

---

## 1. Completed Stages & Verified Components

### Corpus & Ingestion (`configs/corpus.yaml`, `src/ingestion/`)
- **5 Active Documents (512 pages total):** `DOC-001` (DR-TB, 82p), `DOC-002` (Anemia Mukt Bharat June 2026 candidate, 146p), `DOC-003` (Routine Immunization Manual, 272p), `DOC-004` (WHO Anaemia Fact Sheet, 6p), `DOC-005` (WHO TB Fact Sheet, 6p). `DOC-002-OLD` (2018) is excluded (`active: false`).
- **Processed Corpus (`data/processed/quality_checked_pages.jsonl`):** `512` page records (`3,050,787` bytes; SHA-256 `067a0813cbdc5195b869fac555a184238b7cee82c137f144ea94625b90517036`): `392` `acceptable_pending_validation`, `77` `manual_review`, `25` `critical_review`, `18` `empty`.

### Dataset & Frozen v3.1 Snapshot (`data/eval/`)
- `data/eval/questions.jsonl`: `200` records (`50` base questions × `4` languages: `en`, `hi`, `te`, `hinglish`).
- Frozen `stage4-v3.1-20261211` snapshot (`questions.jsonl` SHA-256 `9bca7d76...`, `benchmark_eligibility_manifest.jsonl` SHA-256 `739c6d52...`):
  - **Subset A (`primary_eval`, answerable):** `31` `base_id`s / `124` queries (`31` per language).
  - **Subset B (`primary_eval`, unanswerable):** `5` `base_id`s / `20` queries (`UNA-001`–`UNA-005`).
  - **Excluded (`excluded_uncertain`):** `14` `base_id`s / `56` queries (including all `10` `DOC-002` items).

### Retrieval, Neural Dense & Statistical Validation (`src/`, `notebooks/`, `experiments/`)
- **Historical Baselines:** v1 (`experiments/results/`) and audited v2 (`experiments/results_v2/benchmark_summary.csv`, `180` answerable queries) preserved untouched.
- **Stage 4.1 (`experiments/results_v3/`):** Frozen v3.1 BM25 baselines (`baseline_results.csv`) and unanswerable abstention baselines (`abstention_results.csv`).
- **Stage 4.2 (`experiments/results_v3/dense/`):** Frozen v3.1 `hashing-ngram-768` dense and hybrid baselines (`dense_results.csv`).
- **Stage 4.3 & Revision-Pinned Rerun (`experiments/colab/stage4_3_input_bundle/`):** Evaluated `BAAI/bge-m3`, `intfloat/multilingual-e5-base`, and `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` on Colab T4 GPU with pinned HF commit SHAs and per-query export (`stage4_3_neural_dense_revision_pinned_outputs/neural_per_query_results.csv`).
- **Stage 4.4B (`experiments/results_v3/validation/final_metric_audit/`):** Audited binary hit@K vs. fractional recall (`0/372` mismatches under `src/evaluation/metrics.py`) and exported `bm25_per_query_results.csv` (`124` rows, `0.0000` delta vs. Stage 4.1).
- **Stage 4.5 (`experiments/results_v3/validation/paired_cluster_bootstrap/`):** `5,000`-replicate `base_id`-grouped paired cluster bootstrap (`seed=42`, `31` clusters).

---

## 2. Explicit Human-Validation & Provenance Limitations

1. **Human Validation (`reports/human_validation_status.md`):** All `200` records retain `review_status: "pending_human_validation"`. Only `en` (`50/50`) has single-reviewer screening (`36` approved, `14` uncertain; `0` independently verified by >=2 reviewers); `hi`, `te`, and `hinglish` have `0/50` human reviews.
2. **DOC-002 Provenance:** Sourced from a Studocu-labelled PDF; unverified against an official government release (excluded from `primary_eval` in v3.1).
3. **Historical Corpus Checksum:** Stage 4.1 and Stage 4.2 run metadata did not record a SHA-256 for `quality_checked_pages.jsonl`; byte-for-byte historical corpus identity with earlier runs cannot be cryptographically established (`reports/stage4_3_corpus_provenance.md`).

---

## 3. Pending Work

- Real API-backed machine translation (`OpenAICompatibleTranslator`) comparison against `oracle_paired_en`.
- Neural cross-encoder reranking (`BAAI/bge-reranker-v2-m3`) and grounded LLM generation on v3.1.
- End-to-end API latency and cost evaluation (RQ5).
- Native-speaker human validation of `hi`, `te`, and `hinglish` queries/translations and official verification of `DOC-002`.
