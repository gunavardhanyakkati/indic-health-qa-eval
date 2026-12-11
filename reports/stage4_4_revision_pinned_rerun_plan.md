# Stage 4.4 Remediation — Revision-Pinned Rerun Plan & Audit Report

**Date:** 2026-12-11  
**New Colab Notebook:** [`notebooks/stage4_3_neural_dense_revision_pinned.ipynb`](file:///c:/project/indic-health-qa-eval/notebooks/stage4_3_neural_dense_revision_pinned.ipynb)  
**Target Output Directory:** `experiments/results_v3/neural_dense_revision_pinned/`  
**Immutable Input Bundle:** [`experiments/colab/stage4_3_input_bundle/stage4_3_input_bundle.zip`](file:///c:/project/indic-health-qa-eval/experiments/colab/stage4_3_input_bundle/stage4_3_input_bundle.zip) (`19` checksums untouched & verified)

---

## 1. Why a Revision-Pinned Rerun Is Required

The original Stage 4.3 Colab run ([`stage4_3_neural_dense_outputs/`](file:///c:/project/indic-health-qa-eval/experiments/colab/stage4_3_input_bundle/stage4_3_neural_dense_outputs/stage4_3_neural_dense_report.md)) produced valid aggregate metrics, but:
1. It did **not** export per-query metrics or retrieved chunk IDs, blocking Stage 4.4 `base_id`-grouped paired bootstrap validation and BGE-M3 error analysis.
2. `auto_model.config._commit_hash` returned `None` under `transformers 5.24.1` / `sentence-transformers 5.7.0`, leaving `"revision": null` (`"unknown"`) for all three models.

---

## 2. Differences Between Original Stage 4.3 and the Revision-Pinned Rerun

| Aspect | Original Stage 4.3 (`stage4_3_neural_dense.ipynb`) | Revision-Pinned Rerun (`stage4_3_neural_dense_revision_pinned.ipynb`) |
| :--- | :--- | :--- |
| **Output directory** | `experiments/results_v3/neural_dense/` | `experiments/results_v3/neural_dense_revision_pinned/` (original preserved untouched) |
| **HF revision handling** | Loaded default Hub branch; post-hoc `config._commit_hash` returned `None` | Calls `huggingface_hub.model_info(model_id).sha` **before** loading, passes `revision=revision_sha` explicitly to `SentenceTransformer(..., revision=revision_sha)`, and records `revision_sha` in all outputs |
| **Per-query export** | Not exported | Exports `neural_per_query_results.csv` (`124` rows/model with `query_id`, `base_id`, `lang`, `model_id`, `model_revision`, `recall_at_5`, `recall_at_10`, `mrr`, `ndcg_at_10`, `retrieved_chunk_ids_at_5`, `retrieved_chunk_ids_at_10`, `relevant_chunk_ids`, `first_relevant_rank`) |
| **Verification & diff** | Asserts `124` queries and `529` chunks | Also asserts `124` unique `query_id`s, `31` per language, single consistent `model_revision` per model, exact aggregate parity from per-query rows, and logs deltas vs. original Stage 4.3 CSV without overwriting |
| **Algorithms & data** | Frozen `stage4-v3.1-20261211`, `529` `fixed_token` `512/64` chunks, `SentenceTransformerEmbedder`, `DenseFaissRetriever`, `src.evaluation.metrics` | **Identical** (`PinnedSentenceTransformerEmbedder` subclasses `SentenceTransformerEmbedder`, preserving E5 `query:`/`passage:` prefixes and `normalize_embeddings=True`) |

> [!NOTE]
> The commit SHAs captured by `model_info(model_id).sha` during this rerun reflect the HuggingFace Hub HEAD at rerun time and **must not** be claimed as the unrecorded revisions from the original Stage 4.3 run.

---

## 3. Validation Status (Pre-Colab)

- **Notebook JSON & Python AST (`notebooks/stage4_3_neural_dense_revision_pinned.ipynb`):** **PASS** (`nbformat 4`, `7` cells, all `6` code cells passed `ast.parse`).
- **Immutable Bundle Integrity (`experiments/colab/stage4_3_input_bundle/`):** **PASS** (all `19` file checksums in `input_checksums.json` untouched and verified).
- **Test Suite (`.venv\Scripts\python.exe -m pytest -q`):** **PASS** (`27 passed in 4.69s`).

---

## 4. Colab Execution Instructions

1. Upload [`notebooks/stage4_3_neural_dense_revision_pinned.ipynb`](file:///c:/project/indic-health-qa-eval/notebooks/stage4_3_neural_dense_revision_pinned.ipynb) to Colab (with GPU runtime) alongside the existing `stage4_3_input_bundle.zip` in Google Drive.
2. Mount Drive and extract `stage4_3_input_bundle.zip` to `/content/stage4_3_input_bundle`.
3. Run **Cells 1–6** sequentially.
4. Download `stage4_3_neural_dense_revision_pinned_outputs.zip` (containing `neural_per_query_results.csv`, `neural_dense_results.csv`, `neural_dense_run_metadata.json`, and `revision_pinned_rerun_report.md`) and place its contents in `experiments/results_v3/neural_dense_revision_pinned/` to unblock Stage 4.4 paired bootstrap and BGE-M3 error analysis.
