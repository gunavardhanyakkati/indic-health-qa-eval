# Stage 4.3 Corpus Provenance Check

**Check Date:** 2026-12-11  
**Target Corpus:** `data/processed/quality_checked_pages.jsonl`  
**Target Chunk File:** `data/processed/chunks_fixed_token_512.jsonl`  
**Scope:** Read-only provenance, git history, SHA-256, and baseline CSV accessibility verification. No frozen v3.1 files, historical results, or notebook files were modified, and no experiments were executed.

---

## 1. Git Status and Commit History (`git status` / `git log`)

- **Git Tracking Status:**
  - `.gitignore` (line 47) ignores `data/processed/`.
  - `git ls-files data/processed/` returned **empty**.
  - `git check-ignore -v data/processed/quality_checked_pages.jsonl data/processed/chunks_fixed_token_512.jsonl` confirmed both files are ignored by `.gitignore:47:data/processed/`.
  - `git log -n 10 --stat -- data/processed/quality_checked_pages.jsonl data/processed/chunks_fixed_token_512.jsonl experiments/results_v3/` returned **empty** (no commits exist for these files).
- **Conclusion:** Neither `data/processed/quality_checked_pages.jsonl` nor `data/processed/chunks_fixed_token_512.jsonl` has ever been committed to git. Therefore, git history cannot verify whether their contents changed since Stage 4.1 or Stage 4.2.

---

## 2. Current Corpus SHA-256 Checksums & File Metadata

| File | SHA-256 | Size (bytes) | Local `LastWriteTime` |
| :--- | :--- | :---: | :--- |
| `data/processed/quality_checked_pages.jsonl` | `067a0813cbdc5195b869fac555a184238b7cee82c137f144ea94625b90517036` | `3,050,787` | `2026-12-11 15:53:40` (UTC+05:30) |
| `data/processed/chunks_fixed_token_512.jsonl` | `370e19fb8496a004d2b2a971a120b72c5dd04bf2b88ec1b49ace93af023b7344` | `946,257` | `2026-12-11 16:12:21` (UTC+05:30) |

---

## 3. Stage 4.1 and Stage 4.2 Runner Inputs & Metadata

- **Stage 4.1** ([`experiments/results_v3/stage4_1_baseline_report.md`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/stage4_1_baseline_report.md#L20), [`experiments/results_v3/run_metadata.json`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/run_metadata.json#L5-L8)):
  - Report specifies `data/processed/quality_checked_pages.jsonl` with `fixed_token` (`512 / 64`, `529` chunks).
  - `run_metadata.json` records `checksums_sha256` only for `questions.jsonl` and `benchmark_eligibility_manifest.jsonl`; **no corpus checksum is recorded**.
  - Timestamp: `2026-12-11T16:52:43.778899+00:00` (`22:22:43` local).
- **Stage 4.2** ([`experiments/results_v3/dense/dense_run_metadata.json`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/dense/dense_run_metadata.json#L4-L33)):
  - Metadata records `chunking: {"strategy": "fixed_token", "chunk_size": 512, "overlap": 64, "n_chunks": 529}` and `checksums_sha256` only for `questions.jsonl` and `benchmark_eligibility_manifest.jsonl`; **no corpus path or corpus checksum is recorded**.
  - Timestamp: `2026-12-11T16:55:59.244166+00:00` (`22:25:59` local).
- **Runner Scripts:**
  - [`experiments/run_benchmark.py`](file:///c:/project/indic-health-qa-eval/experiments/run_benchmark.py#L240) loads `pages_path: data/processed/quality_checked_pages.jsonl` (from [`configs/experiments.yaml`](file:///c:/project/indic-health-qa-eval/configs/experiments.yaml#L5)).
  - [`scripts/run_dense_baseline.py`](file:///c:/project/indic-health-qa-eval/scripts/run_dense_baseline.py#L27-L31) defaults to `--chunks data/processed/chunks_fixed_token_512.jsonl`.

---

## 4. Historical Corpus Identity Assessment (Explicit Limitation)

- **Limitation:** Historical byte-for-byte corpus identity between the current `data/processed/quality_checked_pages.jsonl` and the exact file used during Stage 4.1 and Stage 4.2 **cannot be cryptographically established**, because:
  1. `data/processed/` is gitignored and was never committed to git.
  2. Neither Stage 4.1 (`run_metadata.json`) nor Stage 4.2 (`dense_run_metadata.json`) recorded a corpus SHA-256 checksum.
- Matching chunk counts (`529` chunks) and matching file timestamps (`quality_checked_pages.jsonl` modified at `15:53:40` local, prior to `chunks_fixed_token_512.jsonl` at `16:12:21` and Stage 4.1/4.2 runs at `22:22:43` / `22:25:59` local) are consistent with the file being unchanged, **but do not constitute cryptographic checksum verification**.
- Because historical corpus identity cannot be cryptographically confirmed, [`notebooks/stage4_3_neural_dense.ipynb`](file:///c:/project/indic-health-qa-eval/notebooks/stage4_3_neural_dense.ipynb) was **not** modified to hardcode a historical corpus checksum.

---

## 5. Baseline CSV Accessibility from Repository Root

When run from `REPO_ROOT` (`c:\project\indic-health-qa-eval`), both CSV files required by Cell 5 of `notebooks/stage4_3_neural_dense.ipynb` exist and are readable:

- [`experiments/results_v3/baseline_results.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/baseline_results.csv) — **Present** (`3,016` bytes, modified `2026-12-11 22:22:43` local).
- [`experiments/results_v3/dense/dense_results.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/dense/dense_results.csv) — **Present** (`3,873` bytes, modified `2026-12-11 22:25:59` local).

> [!IMPORTANT]
> **Colab Deployment Note:** Because `data/processed/` is gitignored and `experiments/results_v3/` and `notebooks/` are currently untracked in `git status`, a fresh `git clone` in Google Colab will **not** include `data/processed/quality_checked_pages.jsonl`, `experiments/results_v3/baseline_results.csv`, or `experiments/results_v3/dense/dense_results.csv` unless the working directory is uploaded/mounted (e.g., via Google Drive) or the Stage 4.1–4.3 artifacts are committed/transferred.
