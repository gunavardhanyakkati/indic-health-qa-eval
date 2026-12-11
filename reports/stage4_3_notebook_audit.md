# Stage 4.3 Notebook Pre-Execution Audit (`notebooks/stage4_3_neural_dense.ipynb`)

**Audit Date:** 2026-12-11  
**Target Notebook:** [`notebooks/stage4_3_neural_dense.ipynb`](file:///c:/project/indic-health-qa-eval/notebooks/stage4_3_neural_dense.ipynb)  
**Target Snapshot:** `data/eval/snapshots/stage4-v3.1-20261211/`  
**Scope:** Static code, metadata, and checksum audit prior to Google Colab execution. No notebook cells or experiments were executed, and no benchmark data or notebook files were modified.

---

## Summary Checklist

| Category | Check | Status | Notes |
| :--- | :--- | :---: | :--- |
| **1. Corpus Reproducibility** | Exact corpus file identified (`data/processed/quality_checked_pages.jsonl`) | **PASS** | Cell 2 sets `PAGES_PATH` to `data/processed/quality_checked_pages.jsonl`; Cell 3 chunks with `fixed_token` (`chunk_size=512`, `overlap=64`). |
| **1. Corpus Reproducibility** | Matches Stage 4.1 & Stage 4.2 corpus configuration & chunk output | **PASS** | Stage 4.1 (`stage4_1_baseline_report.md`) used `quality_checked_pages.jsonl` (`529` chunks); in-memory re-chunking matches `data/processed/chunks_fixed_token_512.jsonl` (`370e19fb...`) identically. |
| **1. Corpus Reproducibility** | Existing run metadata contains corpus SHA-256 checksum | **NEEDS ATTENTION** | Neither `experiments/results_v3/run_metadata.json`, `experiments/results_v3/dense/dense_run_metadata.json`, nor `snapshot_manifest.json` records a SHA-256 for `quality_checked_pages.jsonl`. Notebook only asserts `len(chunks) == 529`. |
| **2. Model Implementation** | `SentenceTransformerEmbedder` & `HashingNgramEmbedder` inspected | **PASS** | Implemented in [`src/embeddings/embedder.py`](file:///c:/project/indic-health-qa-eval/src/embeddings/embedder.py). `HashingNgramEmbedder` is not re-run in Cell 4; Stage 4.2 CSV is loaded read-only in Cell 5. |
| **2. Model Implementation** | E5 `query: ` and `passage: ` prefixes applied correctly | **PASS** | `self._is_e5 = "e5" in model_name.lower()` prepends `"passage: "` in `encode_passages` and `"query: "` in `encode_queries` only for `intfloat/multilingual-e5-base`. |
| **2. Model Implementation** | BGE-M3 (`BAAI/bge-m3`) uses supported encoding interface | **PASS** | Uses `SentenceTransformer("BAAI/bge-m3", device=device).encode(..., normalize_embeddings=True)` without E5 prefixes, which is supported for dense retrieval. |
| **2. Model Implementation** | MPNet (`paraphrase-multilingual-mpnet-base-v2`) encoding interface | **PASS** | Uses `SentenceTransformer(..., device=device).encode(..., normalize_embeddings=True)` without prefixes. |
| **2. Model Implementation** | Embedding dimensions consistent between queries and documents | **PASS** | Both `encode_passages` and `encode_queries` use the same `SentenceTransformer` instance; `DenseFaissRetriever.build` initializes `faiss.IndexFlatIP(dim)` from `embeddings.shape[1]`. |
| **2. Model Implementation** | L2 normalization & inner-product similarity applied consistently | **PASS** | `SentenceTransformerEmbedder` passes `normalize_embeddings=True`, and `DenseFaissRetriever` additionally applies `l2_normalize(...)` to both passage and query vectors before `faiss.IndexFlatIP`. |
| **2. Model Implementation** | No silent model substitution after initialization failure | **PASS** | Cell 4 catches exceptions per model, prints the error, and appends to `model_failures` without falling back to `hashing-ngram-768` or any other model. |
| **3. Evaluation Correctness** | All `124` answerable `primary_eval` records evaluated | **PASS** | Cell 3 filters `elig_by_qid[q["question_id"]] == "primary_eval" and q["answerable"] is True` and asserts `len(ans_subset) == 124` and `31` unique `base_id`s (`31` each for `en`, `hi`, `te`, `hinglish`). |
| **3. Evaluation Correctness** | All models use identical chunks and relevance mappings | **PASS** | `chunks` and `rel_count_by_base` are constructed once in Cell 3 before the Cell 4 model loop and are never mutated. |
| **3. Evaluation Correctness** | Relevance mapped correctly using `base_id` | **PASS** | Verified `0` mismatches across all `base_id`s in `stage4-v3.1-20261211/questions.jsonl` (`doc_id`, `evidence_pages`, and `answerable` are identical across all 4 language variants per `base_id`). |
| **3. Evaluation Correctness** | Recall@K, MRR, and nDCG@10 match existing implementations | **PASS** | Notebook imports `is_chunk_relevant`, `score_query_results`, and `aggregate_metrics` directly from `src.evaluation` ([`src/evaluation/metrics.py`](file:///c:/project/indic-health-qa-eval/src/evaluation/metrics.py)), passing `total_relevant=rel_count_by_base[q["base_id"]]` for corpus-level IDCG@10. |
| **3. Evaluation Correctness** | Per-language and overall metrics match Stage 4.1 definitions | **PASS** | Uses `aggregate_metrics` for `"overall"` and each of `("en", "hi", "te", "hinglish")`. (Minor note: `recall_at_1` and `grouped_bootstrap_ci` are omitted from the CSV schema.) |
| **3. Evaluation Correctness** | Oracle results excluded from ordinary model rankings | **PASS** | Cell 5 places `rq3_bm25_ft512_oracle_en` under a separate `### Upper-Bound Reference (Excluded from Ordinary Rankings)` section. |
| **4. Snapshot Integrity** | `stage4-v3.1-20261211` `questions.jsonl` SHA-256 matches `snapshot_manifest.json` | **PASS** | `9bca7d760b877b7f920d57acf667d1588197fe74faa3f90f4aa613fd4b3a7528` |
| **4. Snapshot Integrity** | `stage4-v3.1-20261211` `benchmark_eligibility_manifest.jsonl` SHA-256 matches `snapshot_manifest.json` | **PASS** | `739c6d527f5702a885b5040e9aae780603cc0aacb0e7fce70f179fb3fad73ffc` |
| **5. Notebook Integrity** | Notebook JSON structure & Python AST syntax valid | **PASS** | Valid `nbformat 4.5` JSON (`7` cells: `1` markdown, `6` code); all `6` code cells pass `ast.parse`. |

---

## Detailed Findings

### 1. Corpus Reproducibility

- **Notebook corpus path & chunking:**
  - Cell 2 sets `PAGES_PATH = REPO_ROOT / "data" / "processed" / "quality_checked_pages.jsonl"`.
  - Cell 3 loads `pages = load_pages(PAGES_PATH)` and runs `chunk_corpus(pages, ChunkConfig(strategy="fixed_token", chunk_size=512, overlap=64))`, asserting `len(chunks) == 529`.
- **Comparison with Stage 4.1 and Stage 4.2:**
  - [`experiments/results_v3/stage4_1_baseline_report.md`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/stage4_1_baseline_report.md#L20) states Stage 4.1 used `data/processed/quality_checked_pages.jsonl` with `fixed_token` `512 / 64` (`529` chunks).
  - [`experiments/results_v3/dense/dense_run_metadata.json`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/dense/dense_run_metadata.json#L28-L33) records `fixed_token`, `chunk_size: 512`, `overlap: 64`, `n_chunks: 529`.
  - Read-only verification confirmed that chunking the current `data/processed/quality_checked_pages.jsonl` in memory produces `529` chunks that are **exact-equal** (`chunks == saved_chunks`) to [`data/processed/chunks_fixed_token_512.jsonl`](file:///c:/project/indic-health-qa-eval/data/processed/chunks_fixed_token_512.jsonl) and `data/processed/indexes/hashing_ft512/chunks.jsonl` (both SHA-256 `370e19fb8496a004d2b2a971a120b72c5dd04bf2b88ec1b49ace93af023b7344`).
- **Missing corpus checksum in run metadata (`NEEDS ATTENTION`):**
  - [`experiments/results_v3/run_metadata.json`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/run_metadata.json#L5-L8) and [`experiments/results_v3/dense/dense_run_metadata.json`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/dense/dense_run_metadata.json#L4-L7) only store SHA-256 checksums for `questions.jsonl` and `benchmark_eligibility_manifest.jsonl`.
  - [`data/eval/snapshots/stage4-v3.1-20261211/snapshot_manifest.json`](file:///c:/project/indic-health-qa-eval/data/eval/snapshots/stage4-v3.1-20261211/snapshot_manifest.json#L63-L71) likewise only hashes evaluation/review files, not `quality_checked_pages.jsonl`.
  - Current `data/processed/quality_checked_pages.jsonl` has SHA-256 `067a0813cbdc5195b869fac555a184238b7cee82c137f144ea94625b90517036` (`3,050,787` bytes).
- **How to establish the frozen corpus version:**
  1. Confirm via git history/status that `data/processed/quality_checked_pages.jsonl` and `data/processed/chunks_fixed_token_512.jsonl` have not been modified since the Stage 4.1 and Stage 4.2 runs.
  2. Optionally verify exact reproduction of a deterministic baseline (e.g., Stage 4.1 `rq4_bm25_ft512_native` or Stage 4.2 `rq1_dense_ft512`) against `experiments/results_v3/baseline_results.csv` / `dense_results.csv` before uploading to Colab.
  3. Record the frozen corpus SHA-256 (`067a0813cbdc5195b869fac555a184238b7cee82c137f144ea94625b90517036` for `quality_checked_pages.jsonl`, and/or `370e19fb8496a004d2b2a971a120b72c5dd04bf2b88ec1b49ace93af023b7344` for `chunks_fixed_token_512.jsonl`) in a corpus manifest and verify it in Colab alongside the snapshot checksums.

### 2. Model-Specific Implementation

- **`SentenceTransformerEmbedder`** ([`src/embeddings/embedder.py`](file:///c:/project/indic-health-qa-eval/src/embeddings/embedder.py#L90-L130)):
  - Detects E5 models via `self._is_e5 = "e5" in model_name.lower()`.
  - Prepends `"passage: "` in `encode_passages` and `"query: "` in `encode_queries` for `intfloat/multilingual-e5-base`, and leaves `BAAI/bge-m3` and `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` unprefixed.
  - Calls `self._model.encode(..., batch_size=batch_size, normalize_embeddings=True, show_progress_bar=False)` and casts to `np.float32`.
- **`DenseFaissRetriever`** ([`src/retrieval/dense.py`](file:///c:/project/indic-health-qa-eval/src/retrieval/dense.py#L43-L88)):
  - Calls `l2_normalize(embedder.encode_passages(...))` during `build()` and constructs `faiss.IndexFlatIP(dim)`.
  - Calls `l2_normalize(self.embedder.encode_queries([query]))` during `retrieve()`.
  - Dimension `dim` is shared between passages and queries because both come from the same `SentenceTransformer` model.
- **No silent fallback:**
  - Cell 4 wraps each model run in `try ... except Exception as exc:` and records failures in `model_failures`, logging them to `neural_dense_run_metadata.json` and `stage4_3_neural_dense_report.md` without substituting `HashingNgramEmbedder`.

### 3. Evaluation Correctness

- **Subset & Counts:** `124` answerable `primary_eval` queries (`31` base IDs × `4` languages: `31` `en`, `31` `hi`, `31` `te`, `31` `hinglish`).
- **Relevance & `base_id` Mapping:** `rel_count_by_base[bid]` is computed once per `base_id` using `is_chunk_relevant(c, q)`. Verification of `stage4-v3.1-20261211/questions.jsonl` confirmed `0` mismatches in `doc_id`, `evidence_pages`, or `answerable` across the 4 language variants of any `base_id`.
- **Metric Parity:** Uses `score_query_results` and `aggregate_metrics` from `src.evaluation`, matching [`experiments/run_benchmark.py`](file:///c:/project/indic-health-qa-eval/experiments/run_benchmark.py).
- **Oracle Exclusion:** `rq3_bm25_ft512_oracle_en` is separated into `### Upper-Bound Reference (Excluded from Ordinary Rankings)` in Cell 5.

### 4. Snapshot Integrity

- `data/eval/snapshots/stage4-v3.1-20261211/questions.jsonl`
  - Observed SHA-256: `9bca7d760b877b7f920d57acf667d1588197fe74faa3f90f4aa613fd4b3a7528`
  - Manifest SHA-256: `9bca7d760b877b7f920d57acf667d1588197fe74faa3f90f4aa613fd4b3a7528` (**MATCH**)
- `data/eval/snapshots/stage4-v3.1-20261211/benchmark_eligibility_manifest.jsonl`
  - Observed SHA-256: `739c6d527f5702a885b5040e9aae780603cc0aacb0e7fce70f179fb3fad73ffc`
  - Manifest SHA-256: `739c6d527f5702a885b5040e9aae780603cc0aacb0e7fce70f179fb3fad73ffc` (**MATCH**)

---

## Notebook Modifications

- **None.** No concrete correctness bugs were found in [`notebooks/stage4_3_neural_dense.ipynb`](file:///c:/project/indic-health-qa-eval/notebooks/stage4_3_neural_dense.ipynb); the notebook was left unmodified and passed JSON + Python AST validation across all 6 code cells.

---

## Exact Remaining Actions Before Colab Execution

1. **Establish & record the frozen corpus checksum:**
   - Confirm via `git status` / `git log` that `data/processed/quality_checked_pages.jsonl` (SHA-256 `067a0813cbdc5195b869fac555a184238b7cee82c137f144ea94625b90517036`) is unchanged since Stage 4.1 and Stage 4.2.
   - Verify in Colab after cloning/mounting that `sha256` of `data/processed/quality_checked_pages.jsonl` equals `067a0813cbdc5195b869fac555a184238b7cee82c137f144ea94625b90517036` (and optionally record it in `neural_dense_run_metadata.json`).
2. **Verify Colab repo & runtime prerequisites:**
   - Ensure the Colab environment has the repository cloned or Drive-mounted with `experiments/results_v3/baseline_results.csv` and `experiments/results_v3/dense/dense_results.csv` present (Cell 5 reads both).
   - Select a GPU runtime (e.g., T4 15–16 GB VRAM) and ensure HuggingFace Hub network access is available to download `intfloat/multilingual-e5-base`, `BAAI/bge-m3`, and `sentence-transformers/paraphrase-multilingual-mpnet-base-v2`.
3. **Execute Cells 1–6 sequentially in Colab** and download `stage4_3_neural_dense_outputs.zip` (`neural_dense_results.csv`, `neural_dense_run_metadata.json`, `stage4_3_neural_dense_report.md`).
