# Indic Health QA Eval

A reproducible research benchmark for evaluating multilingual retrieval and RAG systems on Indian public-health guidelines across **English (`en`)**, **Hindi (`hi`)**, **Telugu (`te`)**, and **Hinglish (`hinglish`)**.

> **Disclaimer:** This project is an information-retrieval and RAG evaluation benchmark, **not** a clinically validated medical chatbot.

## Repository Structure

- `configs/corpus.yaml`: Active corpus registry (`DOC-001`..`DOC-005`, 512 pages total).
- `configs/experiments.yaml`: Reproducible local CPU benchmark sweep (RQ1–RQ5).
- `configs/experiments_colab.yaml`: Colab GPU sweep (`multilingual-e5-base`, `bge-m3`, `paraphrase-multilingual-mpnet-base-v2`, `bge-reranker-v2-m3`).
- `data/eval/`: `questions.jsonl` (200 records), `pilot_questions.jsonl` (24 records), `dataset_metadata.json`.
- `src/ingestion/`: PDF extraction (`pdf_loader.py`), cleaning (`text_cleaner.py`), quality audit (`quality_audit.py`).
- `src/chunking/`: Fixed-token (256/512/1024), recursive character, and sentence chunkers.
- `src/embeddings/`: Normalized embedding interfaces (CPU hashing baseline + `SentenceTransformerEmbedder`).
- `src/retrieval/`: FAISS dense (`dense.py`), `BM25Okapi` (`bm25.py`), hybrid RRF/weighted (`hybrid.py`), and rerankers (`reranker.py`).
- `src/translation/`: Native vs. translate-then-retrieve (`OracleEnglishTranslator`, `OpenAICompatibleTranslator`).
- `src/generation/`: Grounded RAG generation with citations and safety abstention.
- `src/evaluation/`: Retrieval/generation metrics, `base_id`-grouped bootstrap CIs, and W&B/CSV tracker.
- `reports/`: `project_status.md`, `methodology.md`, `experiment_results.md`, `findings.md`, `failure_analysis.md`.

## Setup & Reproduction

Use the existing Python 3.11 virtual environment (`.venv`):

```powershell
# 1. Run all unit & integration tests
.\.venv\Scripts\python.exe -m pytest tests/ -v

# 2. Validate evaluation dataset
.\.venv\Scripts\python.exe scripts/validate_dataset.py

# 3. Run full local CPU benchmark (12 experiments)
.\.venv\Scripts\python.exe experiments/run_benchmark.py --config configs/experiments.yaml

# 4. Run failure analysis summary
.\.venv\Scripts\python.exe scripts/analyze_failures.py
```

For Colab GPU experiments (neural multilingual embeddings & cross-encoder reranking):
```bash
pip install sentence-transformers torch wandb
python experiments/run_benchmark.py --config configs/experiments_colab.yaml --device cuda --wandb
```

## Source Caveats
- `DOC-002` (*Anemia Mukt Bharat Abhiyaan Operational Guidelines*, June 2026 candidate) was sourced from a Studocu-labelled PDF and has **not** been independently verified against an official government release.
- Evaluation questions and translations currently carry `review_status: "pending_human_validation"`.
