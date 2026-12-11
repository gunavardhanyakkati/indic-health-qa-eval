# Methodology — `indic-health-qa-eval`

**Updated:** 2026-12-11

## 1. Corpus & Ingestion
The active corpus (`configs/corpus.yaml`) consists of `512` pages across `5` English public-health documents:
- `DOC-001`: *National Guidelines for Management of Drug Resistant TB* (2025, `82` pages)
- `DOC-002`: *Anemia Mukt Bharat Abhiyaan Operational Guidelines* (June 2026 candidate, `146` pages)
- `DOC-003`: *Routine Immunization Manual for Health Workers* (2024, `272` pages)
- `DOC-004`: *WHO Anaemia Fact Sheet* (2025, `6` pages)
- `DOC-005`: *WHO Tuberculosis Fact Sheet* (2026, `6` pages)

An older 2018 Anemia Mukt Bharat document (`DOC-002-OLD`) is marked `active: false` and excluded.

> [!WARNING]
> **Source Provenance Caveat:** `DOC-002` was obtained from a Studocu-labelled PDF (`[studocu.com] - AMB Anemia Mukt Bharat Abhiyaan Operational Guidelines.pdf`). Its authenticity has not been independently verified against an official government source.

Pages are extracted via PyMuPDF (`src/ingestion/pdf_loader.py`), conservatively normalized (`src/ingestion/text_cleaner.py`), and audited (`src/ingestion/quality_audit.py`) into `data/processed/quality_checked_pages.jsonl`.

## 2. Evaluation Dataset & Frozen `stage4-v3.1-20261211` Snapshot
- `data/eval/questions.jsonl` contains **200 records** (`50` `base_id`s × `4` languages: `en`, `hi`, `te`, `hinglish`): `45` answerable base questions (`180` records) and `5` unanswerable/adversarial base questions (`20` records: `UNA-001`–`UNA-005`).
- All records retain `review_status: "pending_human_validation"`; `en` (`50/50`) has single-reviewer screening (`36` approved, `14` uncertain), while `hi`, `te`, and `hinglish` (`0/50` human-reviewed) remain unverified by native-speaker reviewers.
- **Frozen v3.1 Snapshot (`data/eval/snapshots/stage4-v3.1-20261211/`):**
  - `primary_eval` answerable subset: **`31` base IDs (`124` queries: `31` per language)**.
  - `primary_eval` unanswerable subset: **`5` base IDs (`20` queries: `5` per language)**.
  - `excluded_uncertain`: **`14` base IDs (`56` queries)**, including all `10` `DOC-002` items (`AMB-001`–`AMB-010`), `DRTB-008`, `DRTB-009`, `IMM-013`, and `WHOT-002`.

## 3. Chunking, Retrieval, Embeddings, Translation & Generation
- **Chunking (`src/chunking/chunker.py`):** `fixed_token` (`256`, `512`, `1024` tokens; primary v3.1 setting `512/64` yielding `529` chunks), `recursive_char` (`1000` chars), and `sentence` (`1000` chars), skipping empty pages and preserving `doc_id` and `source_page_numbers`.
- **Embeddings (`src/embeddings/embedder.py`):**
  - `HashingNgramEmbedder` (`hashing-ngram-768`, CPU baseline).
  - `SentenceTransformerEmbedder` (L2-normalized embeddings; `query: ` / `passage: ` prefixes for E5).
  - Stage 4.3 revision-pinned Colab rerun (`notebooks/stage4_3_neural_dense_revision_pinned.ipynb`) pins exact HuggingFace commit SHAs via `huggingface_hub.model_info(model_id).sha` before loading `intfloat/multilingual-e5-base`, `BAAI/bge-m3`, and `sentence-transformers/paraphrase-multilingual-mpnet-base-v2`.
- **Retrieval (`src/retrieval/`):** `DenseFaissRetriever` (`faiss.IndexFlatIP` cosine similarity on L2-normalized vectors), `BM25Retriever` (`BM25Okapi` with deterministic tie-breaking), `HybridRetriever` (RRF / min-max weighted), and rerankers (`LexicalOverlapReranker`, `CrossEncoderReranker`).
- **Translation (`src/translation/`):** `OracleEnglishTranslator` (paired English upper-bound lookup by `base_id`), `OpenAICompatibleTranslator`, and `CachedTranslator` (live API translation not yet executed).
- **Generation (`src/generation/`):** `ExtractiveSafeGenerator` and `ExtractiveGuardedGenerator` (heuristic citation and abstention baselines; not clinically validated).

## 4. Relevance, Metrics & Stage 4.5 Paired Cluster Bootstrap
- **Page-Level Relevance (`src/evaluation/metrics.py`):** `is_chunk_relevant` marks a chunk relevant iff `chunk.doc_id == question.doc_id` and `set(chunk.source_page_numbers) & set(question.evidence_pages)` is non-empty.
- **Metrics:**
  - `Recall@K` (`Recall@5`, `Recall@10`): **Binary hit@K** (`1.0 if any(relevances[:k]) else 0.0`; denominator = `1` per query).
  - `MRR`: Reciprocal rank of the first relevant chunk within `top_k=10`.
  - `nDCG@10`: Binary-relevance DCG@10 normalized by corpus-level IDCG@10 (`n_ideal = min(10, |relevant_chunk_ids|)`).
- **Stage 4.5 Paired Cluster Bootstrap (`src/evaluation/cluster_bootstrap.py`, `scripts/run_stage4_5_bootstrap.py`):**
  - Resamples `31` `base_id` clusters with replacement (`5,000` replicates, `seed=42`), preserving all `4` language variants per sampled `base_id` and using identical sampled clusters across BM25, BGE-M3, E5, and MPNet.
  - Reports 95% percentile CIs for individual models and paired differences (`neural_model - bm25`) overall and per language (language-specific comparisons are exploratory).
- **Versioning:** Historical v1 (`experiments/results/`) and v2 (`experiments/results_v2/`, `180` answerable queries) are preserved separately from v3.1 (`experiments/results_v3/`).
