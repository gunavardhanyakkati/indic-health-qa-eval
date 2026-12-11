# Project Status Audit — `indic-health-qa-eval`

**Audit Date:** 2026-12-11  
**Phase:** PHASE 1 — Repository Audit and Data Validation  
**Python Environment:** `.venv\Scripts\python.exe` (Python 3.11.0; system `python` is 3.14.7, so always invoke `.venv\Scripts\python.exe`).

---

## 1. Existing Working Components

### Configuration & Metadata
- `configs/corpus.yaml`: Defines 6 document entries (`DOC-001` through `DOC-005` active; `DOC-002-OLD` marked `active: false`).
- `data/corpus_inspection.csv`: Populated with SHA-256 hashes, page counts, character counts, and previews for all 6 raw PDFs.
- `.env.example`: Defines placeholders for `WANDB_API_KEY`, `LLM_API_KEY`, and `TRANSLATION_API_KEY`.
- `.gitignore`: Properly excludes `.venv/`, `.env`, `wandb/`, `*.safetensors`/`*.pt`/`*.bin`, `*.faiss`/`*.index`, `data/raw/`, and `data/processed/`.

### Ingestion & Audit Pipeline (`src/ingestion/` and `scripts/`)
- `src/ingestion/pdf_loader.py`: Loads `configs/corpus.yaml`, filters `active: true`, extracts text page-by-page using PyMuPDF (`sort=True`), and writes `data/processed/extracted_pages.jsonl`. Imports cleanly.
- `src/ingestion/text_cleaner.py`: Performs conservative Unicode NFC normalization, newline normalization, NBSP replacement, soft-hyphen removal, control-character removal, and whitespace normalization. Preserves `text_raw` and adds `text_cleaned` + `cleaning_metadata`. Writes `data/processed/cleaned_pages.jsonl`. Imports cleanly.
- `src/ingestion/quality_audit.py`: Classifies pages into `acceptable_pending_validation`, `manual_review`, `critical_review`, and `empty` based on character retention ratio (`cleaned_char_count / raw_char_count`). Writes `data/processed/quality_checked_pages.jsonl`. Imports cleanly.
- `scripts/inspect_corpus.py`, `scripts/audit_extraction.py`, `scripts/inspect_candidate_sections.py`, `scripts/inspect_headings.py`: Utility scripts for raw PDF inspection, DOC-003 retention audit, candidate section extraction, and heading discovery.

### Verified Intermediate Data (`data/processed/`)
All three JSONL files exist and contain **512 records** across the 5 active documents (`DOC-002-OLD` is properly excluded):
- `extracted_pages.jsonl` (2,119,357 bytes): 512 records (`DOC-001`: 82, `DOC-002`: 146, `DOC-003`: 272, `DOC-004`: 6, `DOC-005`: 6).
- `cleaned_pages.jsonl` (2,985,042 bytes): 512 records; 18 pages have `is_cleaned_empty: true`.
- `quality_checked_pages.jsonl` (3,050,787 bytes): 512 records with status breakdown:
  - `acceptable_pending_validation`: 392 (`DOC-001`: 74, `DOC-002`: 102, `DOC-003`: 204, `DOC-004`: 6, `DOC-005`: 6)
  - `manual_review`: 77 (`DOC-001`: 5, `DOC-002`: 23, `DOC-003`: 49)
  - `critical_review`: 25 (`DOC-002`: 6, `DOC-003`: 19)
  - `empty`: 18 (`DOC-001`: 3, `DOC-002`: 15)

### Existing Reports
- `reports/extraction_quality_audit.txt`: Audits DOC-003 (68 pages below 50% retention).
- `reports/candidate_immunization_sections.txt`: Extracted candidate sections from DOC-003 pages 41–48, 51–56, 107–123, 157–167, 213–221.

---

## 2. Missing Components

- **Tests (`tests/`)**: Directory exists but contains 0 tests (`pytest` collects 0 items).
- **Evaluation Dataset (`data/eval/`)**: Directory exists but is empty. Missing `pilot_questions.jsonl`, `questions.jsonl`, `dataset_metadata.json`, and dataset validation scripts.
- **Chunking (`src/chunking/`)**: Not yet implemented (fixed token, recursive character, sentence-based).
- **Embeddings & Vector Indexing (`src/embeddings/`, `src/retrieval/`)**: Not yet implemented (dense FAISS indexing, BM25, hybrid, cross-encoder reranking).
- **Translation (`src/translation/`)**: Not yet implemented (translate-then-retrieve vs. native multilingual retrieval).
- **RAG Generation & Safety (`src/generation/`)**: Not yet implemented (grounded answer generation, citations, abstention).
- **Evaluation & Metrics (`src/evaluation/`)**: Not yet implemented (Recall@k, MRR, nDCG@10, base_id-grouped bootstrap CIs, latency/cost tracking, W&B integration).
- **Experiment Configs & Runners (`configs/`, `experiments/`)**: No experiment configs or runner scripts yet.
- **Documentation (`reports/`)**: Missing `methodology.md`, `experiment_results.md`, `findings.md`, `failure_analysis.md`.

---

## 3. Data Issues & Methodological Caveats

1. **DOC-002 Source Provenance Caveat**: `DOC-002` (*Anemia Mukt Bharat Abhiyaan Operational Guidelines*, June 2026 candidate, 146 pages) was obtained from a Studocu-labelled PDF (`[studocu.com] - AMB Anemia Mukt Bharat Abhiyaan Operational Guidelines.pdf`). Its authenticity has **not** been independently verified against an official government source. This caveat must be preserved in all documentation and reports.
2. **Retention-Ratio Metric Artifact**: `pdf_loader.py` uses `page.get_text("text", sort=True)`, which inserts extensive horizontal whitespace padding on multi-column/table pages (e.g., DOC-003 page 264 has 75,843 raw chars vs. 3,632 cleaned chars = 4.8% retention). Consequently, `quality_audit.py` flags 102 pages (`manual_review` + `critical_review`) largely due to whitespace collapsing rather than lost text, though these pages often contain tables/diagrams that still require manual verification before serving as gold evidence.
3. **Empty Pages**: 18 pages (`DOC-001`: 3, `DOC-002`: 15) have zero cleaned text (likely scanned images, cover/divider pages, or blank pages). Chunkers must gracefully skip or handle empty pages.
4. **`data/corpus_metadata.csv`**: Currently contains only the CSV header row with no data rows (redundant with `configs/corpus.yaml` and `data/corpus_inspection.csv`).
5. **Untracked Files in Git**: `reports/`, `scripts/audit_extraction.py`, `scripts/inspect_candidate_sections.py`, `scripts/inspect_headings.py`, and `src/ingestion/quality_audit.py` are currently untracked in Git.
6. **Hardware / Package Availability**: Local environment is CPU-only (`faiss-cpu`, no `torch`, `transformers`, `sentence-transformers`, `wandb` installed yet in `.venv`). Heavyweight GPU models (e.g., `BAAI/bge-m3`, cross-encoders, IndicTrans2) should be verified for CPU feasibility or paired with Colab/API-compatible runners.

---

## 4. Recommended Next Steps

1. **PHASE 2 — Evaluation Dataset**: Design and validate `data/eval/pilot_questions.jsonl` and `data/eval/questions.jsonl` (40–50 base questions grounded in `acceptable_pending_validation` pages across DOC-001..DOC-005, 4 language variants `en`/`hi`/`te`/`hinglish` linked by `base_id`, plus 15–20 unanswerable/adversarial questions) and `scripts/validate_dataset.py` + unit tests.
2. **PHASE 3 — Chunking**: Implement configurable chunkers (fixed token 256/512/1024, recursive character, sentence-based) preserving `chunk_id`, `doc_id`, `title`, `topic`, `evidence_pages`, and handling empty pages, with thorough pytest coverage.
3. **PHASE 4–7 — Retrieval & Reranking**: Build modular retrieval interfaces (dense, BM25, hybrid, cross-encoder reranking) and translation comparison pipelines, with `base_id`-grouped bootstrap CIs and CPU/Colab compatibility.
4. **PHASE 8–10 — Generation, W&B Tracking, & Error Analysis**: Implement grounded RAG generation + abstention, W&B logging, and produce `failure_analysis.md`, `experiment_results.md`, `findings.md`, and `methodology.md`.
