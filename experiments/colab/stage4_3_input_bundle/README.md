# Stage 4.3 Immutable Colab Input Bundle (`stage4_3_input_bundle`)

**Snapshot Version:** `stage4-v3.1-20261211`  
**Git HEAD Reference:** `238e0ce60e0672511368107bd0f8ae277c21c792` (plus bundled `src/` including uncommitted `src/evaluation/metrics.py` updates)  
**Purpose:** Fully self-contained input + code bundle for running [`notebooks/stage4_3_neural_dense.ipynb`](notebooks/stage4_3_neural_dense.ipynb) in Google Colab without requiring a Git clone (protecting against future commits or uncommitted local `src/` changes).

> **Historical Corpus Identity Limitation:** Stage 4.1 and Stage 4.2 did not record corpus SHA-256 checksums, so byte-for-byte historical equivalence with earlier runs cannot be established. All data, baseline CSV, and `src/` code files in this bundle are SHA-256 verified at runtime against `input_checksums.json` before any evaluation runs.

---

## Included Files

- `input_checksums.json` — SHA-256 checksums, byte sizes, snapshot version, `git_head_commit`, and bundle creation timestamp
- `notebooks/stage4_3_neural_dense.ipynb` — Stage 4.3 Colab evaluation notebook
- `data/eval/snapshots/stage4-v3.1-20261211/{questions.jsonl, benchmark_eligibility_manifest.jsonl, snapshot_manifest.json}`
- `data/processed/quality_checked_pages.jsonl`
- `experiments/results_v3/baseline_results.csv`
- `experiments/results_v3/dense/dense_results.csv`
- `src/` — Frozen project modules (`src/__init__.py`, `src/chunking/*`, `src/embeddings/*`, `src/retrieval/*`, `src/evaluation/{__init__.py,metrics.py}`)

---

## Google Drive Upload & Colab Execution Instructions

1. **Upload** `stage4_3_input_bundle.zip` to your Google Drive (e.g., `MyDrive/stage4_3_input_bundle.zip`).
2. **Open Google Colab** with a **GPU runtime** (`Runtime -> Change runtime type -> T4 GPU`).
3. **Mount Google Drive & extract the bundle** (no `git clone` required):
   ```python
   from google.colab import drive
   drive.mount('/content/drive')

   !unzip -q /content/drive/MyDrive/stage4_3_input_bundle.zip -d /content/stage4_3_input_bundle
   ```
4. **Open** `/content/stage4_3_input_bundle/notebooks/stage4_3_neural_dense.ipynb` in Colab (Cell 1 auto-detects `/content/stage4_3_input_bundle` and prioritizes its `src/` on `sys.path`).
5. **Run Cells 1–6 sequentially.** Cell 1 verifies all required external and `src.*` imports; Cell 2 verifies all 18 data/baseline/`src/` SHA-256 checksums against `input_checksums.json` and `snapshot_manifest.json`; Cell 6 packages `neural_dense_results.csv`, `neural_dense_run_metadata.json`, and `stage4_3_neural_dense_report.md` into `stage4_3_neural_dense_outputs.zip`.
