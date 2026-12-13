# Indic Health QA Eval

A reproducible research benchmark for evaluating multilingual retrieval and RAG systems on English public-health guidelines across **English (`en`)**, **Hindi (`hi`)**, **Telugu (`te`)**, and **Hinglish (`hinglish`)**.

> **Disclaimer:** This project is a research information-retrieval and RAG evaluation benchmark, **not** a clinically validated medical system.

---

## 1. Motivation & Research Questions

Public-health guidelines in India (e.g., DR-TB, anemia, routine immunization) are predominantly published as English PDFs, while frontline workers and patients frequently ask questions in Hindi, Telugu, or Romanized Hindi-English (Hinglish). This benchmark evaluates:

- **RQ1 (Chunking):** How do chunking strategies (`fixed_token` 256/512/1024, `recursive_char`, `sentence`) affect retrieval quality?
- **RQ2 (Multilingual Embeddings):** How do neural multilingual dense models (`BAAI/bge-m3`, `intfloat/multilingual-e5-base`, `paraphrase-multilingual-mpnet-base-v2`) compare across `en`, `hi`, `te`, and `hinglish`?
- **RQ3 (Native vs. Translate-Then-Retrieve):** How close does native multilingual retrieval come to an `oracle_paired_en` upper bound and real machine translation (`ai4bharat/indictrans2-indic-en-dist-200M` + `IndicXlit v1.1.3`)?
- **RQ4 (Sparse, Dense, Hybrid, Reranked):** How do dense, BM25, hybrid fusion, and reranked pipelines compare?
- **RQ5 (Quality, Latency, Cost & Safety):** What are the retrieval/generation quality, latency, cost, and abstention trade-offs?

---

## 2. Corpus & Frozen v3.1 Dataset

- **Active Corpus (`configs/corpus.yaml`, 512 pages across 5 English documents):**
  - `DOC-001`: *National Guidelines for Management of Drug Resistant TB* (2025, `82` pages)
  - `DOC-002`: *Anemia Mukt Bharat Abhiyaan Operational Guidelines* (June 2026 candidate, `146` pages)
  - `DOC-003`: *Routine Immunization Manual for Health Workers* (2024, `272` pages)
  - `DOC-004`: *WHO Anaemia Fact Sheet* (2025, `6` pages)
  - `DOC-005`: *WHO Tuberculosis Fact Sheet* (2026, `6` pages)
  - `DOC-002-OLD` (2018) is marked `active: false` and excluded.
- **Full Dataset (`data/eval/questions.jsonl`):** `200` records (`50` base questions × `4` language variants: `en`, `hi`, `te`, `hinglish`).
- **Frozen `stage4-v3.1-20261211` Snapshot (`data/eval/snapshots/stage4-v3.1-20261211/`):**
  - `31` `primary_eval` answerable base questions (`124` query rows: `31` per language).
  - `5` `primary_eval` unanswerable base questions (`20` rows: `UNA-001`–`UNA-005`, `5` per language).
  - `14` `excluded_uncertain` base questions (`56` rows, including all `10` `DOC-002` items `AMB-001`–`AMB-010`, `DRTB-008`, `DRTB-009`, `IMM-013`, `WHOT-002`).

> [!WARNING]
> **Provenance & Validation Caveats:**
> - `DOC-002` was sourced from a Studocu-labelled PDF and has **not** been independently verified against an official government release.
> - All `200` records retain `review_status: "pending_human_validation"`; only `en` (`50/50`) has single-reviewer screening (`36` approved, `14` uncertain), while `hi`, `te`, and `hinglish` (`0/50` human-reviewed) lack independent human verification.

---

## 3. System Architecture & Repository Structure

- `src/ingestion/`: PyMuPDF extraction (`pdf_loader.py`), conservative NFC/whitespace cleaning (`text_cleaner.py`), page-level quality audit (`quality_audit.py`).
- `src/chunking/`: `fixed_token` (256/512/1024), `recursive_char` (1000), `sentence` (1000) chunkers preserving `doc_id` and `source_page_numbers`.
- `src/embeddings/`: `HashingNgramEmbedder` (`hashing-ngram-768` CPU baseline) and `SentenceTransformerEmbedder` (L2-normalized embeddings with `query: `/`passage: ` prefixes for E5).
- `src/retrieval/`: `DenseFaissRetriever` (`faiss.IndexFlatIP`), `BM25Retriever` (`BM25Okapi` with deterministic tie-breaking), `HybridRetriever` (RRF / min-max weighted), and rerankers (`LexicalOverlapReranker`, `CrossEncoderReranker`).
- `src/translation/`: `OracleEnglishTranslator` (upper-bound lookup by `base_id`), `PretranslatedArtifactTranslator`, `hinglish_xlit.py` (`IndicXlit v1.1.3` token-preserving transliteration), `OpenAICompatibleTranslator`, and `CachedTranslator`.
- `src/generation/`: `ExtractiveSafeGenerator` and `ExtractiveGuardedGenerator` (citation + abstention heuristics).
- `src/evaluation/`: Page-level relevance (`is_chunk_relevant`), binary hit@K `recall_at_k`, `mrr_at_k`, corpus-normalized `ndcg_at_k`, `grouped_bootstrap_ci`, and Stage 4.5 `cluster_bootstrap.py`.
- `notebooks/`: `stage4_3_neural_dense.ipynb` and `stage4_3_neural_dense_revision_pinned.ipynb` (Colab GPU evaluation).
- `experiments/colab/stage4_3_input_bundle/`: Self-contained immutable Colab bundle (`input_checksums.json`, `stage4_3_input_bundle.zip`).
- `experiments/results_v3/`: Current v3.1 results (Stage 4.1 BM25/abstention, Stage 4.2 hashing/hybrid, Stage 4.3 neural dense, Stage 4.4B metric audit, Stage 4.5 paired cluster bootstrap). Historical v1/v2 outputs remain preserved in `experiments/results/` and `experiments/results_v2/`.

---

## 4. Neural Experiments, Paired Bootstrap & Verified Findings (v3.1)

Stage 4.3 evaluated three neural multilingual embedding models on the frozen `stage4-v3.1-20261211` `primary_eval` answerable subset (`31` clusters / `124` queries, `529` `fixed_token` `512/64` chunks), and the Stage 4.4 revision-pinned rerun pinned exact HuggingFace commit SHAs and exported per-query results (`experiments/colab/stage4_3_input_bundle/stage4_3_neural_dense_revision_pinned_outputs/`):

- `BAAI/bge-m3` (`1024`-dim, revision `5617a9f61b028005a4858fdac845db406aefb181`)
- `intfloat/multilingual-e5-base` (`768`-dim, revision `d128750597153bb5987e10b1c3493a34e5a4502a`)
- `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` (`768`-dim, revision `4328cf26390c98c5e3c738b4460a05b95f4911f5`)

Stage 4.5 (`scripts/run_stage4_5_bootstrap.py`) ran **paired cluster bootstrap resampling** (`5,000` replicates, `seed=42`, sampling `31` `base_id` clusters with replacement while keeping all `4` language variants paired across models). Key verified findings (`experiments/results_v3/validation/paired_cluster_bootstrap/paired_difference_summary.csv`):

- **`BAAI/bge-m3` vs. BM25 (Overall, `n = 124`):** BGE-M3 (`R@5=0.8871`, `R@10=0.9274`, `MRR=0.7333`, `nDCG@10=0.7731`) outperforms Stage 4.1 BM25 (`R@5=0.7258`, `R@10=0.7903`, `MRR=0.5646`, `nDCG@10=0.5991`) across all four overall metrics, with paired 95% CIs entirely above zero (`ΔR@5=+0.1613 [+0.0645, +0.2581]`, `ΔR@10=+0.1371 [+0.0242, +0.2500]`, `ΔMRR=+0.1687 [+0.0539, +0.2833]`, `ΔnDCG@10=+0.1740 [+0.0732, +0.2742]`).
- **Where BGE-M3 Gains Concentrate:** Exploratory per-language paired CIs show large improvements on **Hindi** (`ΔR@10=+0.2581 [+0.0968, +0.4516]`, `ΔMRR=+0.3000 [+0.1178, +0.4745]`) and **Telugu** (`ΔR@10=+0.3871 [+0.2258, +0.5806]`, `ΔMRR=+0.3659 [+0.2005, +0.5358]`). **English** and **Hinglish** paired CIs include zero and are inconclusive.
- **`intfloat/multilingual-e5-base` and `paraphrase-multilingual-mpnet-base-v2` vs. BM25:** Both underperform BM25 overall, with all four paired 95% CIs entirely below zero (E5 `ΔR@10=-0.1694 [-0.2661, -0.0645]`; MPNet `ΔR@10=-0.3468 [-0.5081, -0.1774]`).
- **Stage 5 Real MT vs. Native Retrieval (`docs/stage5_results.md`, `non_english_93`):** Translating Indic queries via `ai4bharat/indictrans2-indic-en-dist-200M` + `IndicXlit v1.1.3` (`67` PASS, `14` MINOR, `12` FAIL; no native-speaker validation) substantially improves BM25 (`bm25_mt` `R@10=0.9247` vs. `bm25_native` `0.7312`; `ΔR@10=+0.1935 [+0.0968, +0.3011]`, `ΔMRR=+0.2593 [+0.1600, +0.3600]`), whereas `bge_m3_mt` vs. `bge_m3_native` is statistically inconclusive (`ΔR@10=+0.0108 [+0.0000, +0.0323]`, `ΔMRR=-0.0015 [-0.0538, +0.0483]`). Both `bm25_native` and `bge_m3_native` matched Stage 4 with `max_abs_delta = 0.0 <= 1e-12`.

---

## 5. Setup, Tests & Reproduction

Use the Python 3.11 virtual environment (`.venv`):

```powershell
# 1. Run the full test suite (69 tests collected via `pytest --collect-only -q`; run locally to verify)
.\.venv\Scripts\python.exe -m pytest -q

# 2. Validate evaluation dataset & near-duplicate checks
.\.venv\Scripts\python.exe scripts/validate_dataset.py

# 3. Reproduce Stage 4.5 paired cluster bootstrap (uses verified Stage 4.4B CSVs)
.\.venv\Scripts\python.exe scripts/run_stage4_5_bootstrap.py

# 4. Run historical v2 local CPU benchmark (13 experiments -> experiments/results_v2/)
.\.venv\Scripts\python.exe experiments/run_benchmark.py --config configs/experiments.yaml
```

For Google Colab neural dense evaluation, use `notebooks/stage4_3_neural_dense_revision_pinned.ipynb` with the self-contained `experiments/colab/stage4_3_input_bundle/stage4_3_input_bundle.zip` on a T4 GPU runtime.

---

## 6. Stage 6 RAG Generation & Human Evaluation (`reports/stage6_human_evaluation/`)

- **Completed:** Stage 6 controlled RAG generation (`google/gemma-2-9b-it@11c9b309abf73637e4b6f9a3fa1e92e615547819`, `4-bit NF4`; best-available pilot option despite failing the pre-approved Hindi/Telugu `0.85` script-consistency pilot gate at `0.6667 < 0.85`), Tier-1 automated evaluation (`684` condition rows; no 31-cluster paired-bootstrap CIs computed yet), and double-rater adjudicated human evaluation (`96` outputs clustered over `6` `base_id`s across `4` primary systems and `4` languages).
- **Key Caveats:** Pre-adjudication agreement ($\kappa = 0.435–1.000$) is reported separately from adjudicated means; `bge_m3_native` and `bge_m3_mt` have identical adjudicated human-eval means (`1.917` correctness, `1.958` completeness), while `bm25_mt`'s higher mean (`1.875` vs. `bm25_native` `1.708`) is a descriptive sample observation rather than proof of a general causal improvement; `24` standalone `ABSTAIN:` language-quality disagreements were resolved via a post-rating exemption convention not in the original rubric; no statistical significance claims are made on the `6`-cluster human sample.

## 7. Remaining Pending Work

- **Cross-Encoder Reranking:** Neural cross-encoder reranking (`BAAI/bge-reranker-v2-m3`) on `stage4-v3.1-20261211`.
- **Stage 6 Tier-1 Paired Bootstrap:** `31`-cluster paired-bootstrap confidence intervals on Stage 6 Tier-1 automated metrics.
- **Full Multilingual Question Validation:** Independent native-speaker verification of all `150` non-English (`hi`, `te`, `hinglish`) benchmark questions and `DOC-002` official source verification.
