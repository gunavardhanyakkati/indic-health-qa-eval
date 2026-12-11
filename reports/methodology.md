# Methodology — `indic-health-qa-eval`

## 1. Corpus & Ingestion
The active corpus (`configs/corpus.yaml`) consists of 512 pages across 5 English public-health documents:
- `DOC-001`: *National Guidelines for Management of Drug Resistant TB* (2025, 82 pages)
- `DOC-002`: *Anemia Mukt Bharat Abhiyaan Operational Guidelines* (June 2026 candidate, 146 pages)
- `DOC-003`: *Routine Immunization Manual for Health Workers* (2024, 272 pages)
- `DOC-004`: *WHO Anaemia Fact Sheet* (2025, 6 pages)
- `DOC-005`: *WHO Tuberculosis Fact Sheet* (2026, 6 pages)

An older 2018 Anemia Mukt Bharat document (`DOC-002-OLD`) is marked `active: false` and excluded.

> [!WARNING]
> **Source Provenance Caveat:** `DOC-002` was obtained from a Studocu-labelled PDF (`[studocu.com] - AMB Anemia Mukt Bharat Abhiyaan Operational Guidelines.pdf`). Its authenticity has not been independently verified against an official government source.

Pages are extracted via PyMuPDF (`src/ingestion/pdf_loader.py`), conservatively normalized (`src/ingestion/text_cleaner.py`), and audited (`src/ingestion/quality_audit.py`). Only `acceptable_pending_validation` pages were used to ground gold QA pairs.

## 2. Evaluation Dataset
`data/eval/questions.jsonl` contains **200 records** (50 `base_id`s × 4 languages: `en`, `hi`, `te`, `hinglish`):
- **45 answerable base questions** (180 records) grounded in exact `doc_id`, `evidence_pages`, and verbatim `evidence_text` verified by `scripts/validate_dataset.py`.
- **5 unanswerable/adversarial base questions** (20 records: out-of-scope dengue/COVID-19, ambiguous query, false-premise TB discontinuation, and unsafe personalized bedaquiline dosing).
- All records carry `review_status: "pending_human_validation"`, and `hi`/`te`/`hinglish` variants are marked `machine_generated_pending_human_review`.

## 3. Chunking, Retrieval, Translation & Reranking
- **Chunking (`src/chunking/chunker.py`)**: `fixed_token` (256, 512, 1024 tokens), `recursive_char` (1000 chars), and `sentence` (1000 chars), preserving `doc_id` and `source_page_numbers`. Empty pages are skipped.
- **Retrieval (`src/retrieval/`)**:
  - Dense FAISS `IndexFlatIP` on L2-normalized embeddings (`hashing-ngram-768` locally on CPU; `intfloat/multilingual-e5-base`, `BAAI/bge-m3`, and `paraphrase-multilingual-mpnet-base-v2` configured for Colab GPU in `configs/experiments_colab.yaml`).
  - Sparse `BM25Okapi` (`rank-bm25`). Note: BM25 on untranslated `hi`/`te` queries against an English corpus is not a fair lexical baseline and is evaluated alongside translated queries.
  - Hybrid fusion: Reciprocal Rank Fusion (`rrf`) and min-max `weighted` fusion.
  - Second-stage reranking: `lexical-overlap-reranker` (CPU) and `BAAI/bge-reranker-v2-m3` (Colab GPU).
- **Translation (`src/translation/`)**: Native multilingual retrieval vs. translate-then-retrieve (`oracle_paired_en_upper_bound` theoretical ceiling via `base_id` lookup, vs. genuine `OpenAICompatibleTranslator` wrapped in `CachedTranslator` when `TRANSLATION_API_KEY` is set). Hinglish is evaluated as its own category.

## 4. Statistical Evaluation & Versioning
Retrieval relevance is judged at the `(doc_id, evidence_pages)` level (a coarse proxy for passage-level relevance). Metrics (`Recall@1`, `Recall@5`, `Recall@10`, `MRR`, `nDCG@10`, separate `translation_latency_ms` / `retrieval_latency_ms` / `generation_latency_ms`, and `translation_cost_usd` / `generation_cost_usd`) are aggregated with **95% `base_id`-grouped bootstrap confidence intervals** (`n_bootstrap=1000`, `seed=42`). Prior v1 results are preserved in `experiments/results/`; audited v2 results (with corpus-level `IDCG@10` and deterministic BM25 tie-breaking) are stored in `experiments/results_v2/`.
