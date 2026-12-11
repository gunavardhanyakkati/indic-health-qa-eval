# Stage 4.3 Immutable Colab Input Bundle Report

**Date:** 2026-12-11  
**Bundle Directory:** `experiments/colab/stage4_3_input_bundle/`  
**Bundle Archive:** [`experiments/colab/stage4_3_input_bundle/stage4_3_input_bundle.zip`](file:///c:/project/indic-health-qa-eval/experiments/colab/stage4_3_input_bundle/stage4_3_input_bundle.zip)  
**Checksum Manifest:** [`experiments/colab/stage4_3_input_bundle/input_checksums.json`](file:///c:/project/indic-health-qa-eval/experiments/colab/stage4_3_input_bundle/input_checksums.json)  
**Snapshot Version:** `stage4-v3.1-20261211`  
**Bundle Creation Timestamp (UTC):** `2026-12-11T17:08:21.663636+00:00`

> [!NOTE]
> **Historical Corpus Identity Limitation:** Stage 4.1 (`experiments/results_v3/run_metadata.json`) and Stage 4.2 (`experiments/results_v3/dense/dense_run_metadata.json`) did not record corpus SHA-256 checksums, so byte-for-byte historical equivalence with earlier runs cannot be established. The bundle freezes and verifies the current `quality_checked_pages.jsonl` SHA-256 (`067a0813cbdc5195b869fac555a184238b7cee82c137f144ea94625b90517036`) for Stage 4.3 reproducibility.

---

## 1. Files Included & Recalculated SHA-256 Checksums

All 7 required input files were copied into `experiments/colab/stage4_3_input_bundle/` preserving their relative repository paths, and SHA-256 checksums were recalculated directly from the bundled files:

| Relative Path | Size (bytes) | SHA-256 |
| :--- | :---: | :--- |
| `notebooks/stage4_3_neural_dense.ipynb` | `25,474` | `7d89d5a2317e5159322a7e296932008ce43a7957e0066d6c4684d4cb78a663f3` |
| `data/eval/snapshots/stage4-v3.1-20261211/questions.jsonl` | `167,599` | `9bca7d760b877b7f920d57acf667d1588197fe74faa3f90f4aa613fd4b3a7528` |
| `data/eval/snapshots/stage4-v3.1-20261211/benchmark_eligibility_manifest.jsonl` | `85,084` | `739c6d527f5702a885b5040e9aae780603cc0aacb0e7fce70f179fb3fad73ffc` |
| `data/eval/snapshots/stage4-v3.1-20261211/snapshot_manifest.json` | `2,285` | `6c327c471b04a9d3b0e88dbb933e88f5709565c8d18adf2421f84491272ea72e` |
| `data/processed/quality_checked_pages.jsonl` | `3,050,787` | `067a0813cbdc5195b869fac555a184238b7cee82c137f144ea94625b90517036` |
| `experiments/results_v3/baseline_results.csv` | `3,016` | `8b4e5fbb1cc9264846f51ab07f6289f2ac38d0ea857084dac6c99baf7c272ca1` |
| `experiments/results_v3/dense/dense_results.csv` | `3,873` | `9752fa5d8999a04dab3061eb95ded32fa836288824bef6e5f36f211bce3a0e0a` |

Additional bundle metadata files included in the directory and ZIP:
- `input_checksums.json` (`1,771` bytes)
- `README.md` (`2,734` bytes)

---

## 2. Bundle Size & ZIP Validation

- **Total Uncompressed Input Size (9 ZIP entries):** `3,342,623` bytes (`~3.19 MiB`)
- **Compressed Archive (`stage4_3_input_bundle.zip`):** `438,747` bytes (`~428.5 KiB`)
- **ZIP Integrity Check (`zipfile.ZipFile.testzip()`):** **PASS** (`9` entries verified, `0` corrupt entries).
- **Checksum Verification:** All `7` bundled input files verified against `input_checksums.json` (**PASS**).

---

## 3. Notebook Changes & Validation

[`notebooks/stage4_3_neural_dense.ipynb`](file:///c:/project/indic-health-qa-eval/notebooks/stage4_3_neural_dense.ipynb) was updated (and copied identically into the bundle) with the following documented changes:

1. **Cell 1 (`BUNDLE_ROOT` configuration):** Added configurable `BUNDLE_ROOT` (`INDIC_QA_BUNDLE` env var, or auto-detection of `/content/stage4_3_input_bundle`, `/content/drive/MyDrive/stage4_3_input_bundle`, `/content/drive/MyDrive/indic-health-qa-eval/experiments/colab/stage4_3_input_bundle`, `REPO_ROOT/experiments/colab/stage4_3_input_bundle`, or `.`) with an explicit assertion that `input_checksums.json` exists. Never falls back to mutable root-directory data files.
2. **Cell 2 (Strict bundle & snapshot checksum verification):** Locates all 6 required data/baseline inputs (`questions.jsonl`, `benchmark_eligibility_manifest.jsonl`, `snapshot_manifest.json`, `quality_checked_pages.jsonl`, `baseline_results.csv`, `dense_results.csv`) strictly inside `BUNDLE_ROOT`, verifies every file's presence and SHA-256 against `input_checksums.json`, and verifies `questions.jsonl` and `benchmark_eligibility_manifest.jsonl` against `snapshot_manifest.json`.
3. **Cell 5 (Bundle provenance in metadata & report):** Loads `s41_df` and `s42_df` from the verified `BUNDLE_ROOT` paths (`S41_BASELINE_CSV`, `S42_DENSE_CSV`), records `bundle_root`, `bundle_created_utc`, all 6 verified SHA-256 checksums (including `quality_checked_pages.jsonl`), and the `corpus_provenance_note` (historical corpus identity limitation) in `neural_dense_run_metadata.json` and `stage4_3_neural_dense_report.md`.

**Validation Results:**
- Notebook JSON structure (`nbformat 4.5`, `7` cells): **PASS**
- Python AST syntax check (`ast.parse` on all `6` code cells, both workspace copy and bundle copy): **PASS**

---

## 4. Dependencies & External Requirements

- **Repository Code (`src/`):** The bundle contains all gitignored/untracked data and baseline CSVs, while `src/` (`src.chunking`, `src.embeddings`, `src.evaluation`, `src.retrieval`) is tracked in Git and loaded from `REPO_ROOT` in Colab.
- **Python Packages (Colab):** Cell 1 automatically installs `sentence-transformers`, `faiss-cpu`, `rank-bm25`, `numpy`, and `pandas` if missing; `torch` and `transformers` are preinstalled in Colab GPU runtimes.
- **Network / HuggingFace Hub:** Colab must have internet access to download `intfloat/multilingual-e5-base`, `BAAI/bge-m3`, and `sentence-transformers/paraphrase-multilingual-mpnet-base-v2`.

---

## 5. Exact Google Drive Upload & Colab Execution Instructions

1. **Upload to Google Drive:**
   Upload [`experiments/colab/stage4_3_input_bundle/stage4_3_input_bundle.zip`](file:///c:/project/indic-health-qa-eval/experiments/colab/stage4_3_input_bundle/stage4_3_input_bundle.zip) (`438,747` bytes) to Google Drive, e.g. `MyDrive/stage4_3_input_bundle.zip`.
2. **Start a Colab GPU Session:**
   Open Google Colab and select `Runtime -> Change runtime type -> T4 GPU` (or better).
3. **Mount Drive, Clone Repo (`src/`), and Extract Bundle:**
   ```python
   from google.colab import drive
   drive.mount('/content/drive')

   !git clone https://github.com/<your-org-or-user>/indic-health-qa-eval.git /content/indic-health-qa-eval
   !unzip -q /content/drive/MyDrive/stage4_3_input_bundle.zip -d /content/stage4_3_input_bundle
   ```
4. **Open & Run the Notebook:**
   Open `/content/stage4_3_input_bundle/notebooks/stage4_3_neural_dense.ipynb` in Colab (or set `%env INDIC_QA_REPO=/content/indic-health-qa-eval` and `%env INDIC_QA_BUNDLE=/content/stage4_3_input_bundle`) and execute **Cells 1–6 sequentially**.
5. **Collect Outputs:**
   Cell 6 writes and downloads `stage4_3_neural_dense_outputs.zip` containing `neural_dense_results.csv`, `neural_dense_run_metadata.json`, and `stage4_3_neural_dense_report.md`.
