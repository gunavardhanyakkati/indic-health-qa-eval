# Stage 4.3 Code Provenance & Dependency Freeze Report

**Date:** 2026-12-11  
**Target Notebook:** [`notebooks/stage4_3_neural_dense.ipynb`](file:///c:/project/indic-health-qa-eval/notebooks/stage4_3_neural_dense.ipynb)  
**Git HEAD Commit:** `238e0ce60e0672511368107bd0f8ae277c21c792`  
**Bundle Archive:** [`experiments/colab/stage4_3_input_bundle/stage4_3_input_bundle.zip`](file:///c:/project/indic-health-qa-eval/experiments/colab/stage4_3_input_bundle/stage4_3_input_bundle.zip) (`452,989` bytes, `21` entries)  
**Bundle Manifest:** [`experiments/colab/stage4_3_input_bundle/input_checksums.json`](file:///c:/project/indic-health-qa-eval/experiments/colab/stage4_3_input_bundle/input_checksums.json) (`created_utc: 2026-12-11T17:12:13.272405+00:00`)

---

## 1. Local Project Modules Imported by the Notebook

| Notebook Cell | Import Statement | Direct & Transitive Local Modules |
| :--- | :--- | :--- |
| Cell 3 | `from src.chunking import ChunkConfig, chunk_corpus, load_pages` | `src/__init__.py`, `src/chunking/__init__.py`, `src/chunking/chunker.py` |
| Cell 3 | `from src.evaluation import is_chunk_relevant` | `src/evaluation/__init__.py`, `src/evaluation/metrics.py` |
| Cell 4 | `from src.embeddings import build_embedder` | `src/embeddings/__init__.py`, `src/embeddings/embedder.py` |
| Cell 4 | `from src.retrieval import DenseFaissRetriever` | `src/retrieval/__init__.py`, `src/retrieval/dense.py`, `src/retrieval/bm25.py`, `src/retrieval/hybrid.py`, `src/retrieval/reranker.py` |
| Cell 4 | `from src.evaluation import aggregate_metrics, score_query_results` | `src/evaluation/__init__.py`, `src/evaluation/metrics.py` |

---

## 2. Exact Required Source Files & Git HEAD Provenance

- **Git HEAD (`git rev-parse HEAD`):** `238e0ce60e0672511368107bd0f8ae277c21c792`
- **Working-Tree Drift Check (`git diff HEAD --stat -- src/`):**
  - **11 of 12** required `src/` files match `HEAD` (`238e0ce60e0672511368107bd0f8ae277c21c792`).
  - **`src/evaluation/metrics.py` has uncommitted local modifications relative to `HEAD`** (`ndcg_at_k` updated to validate `total_relevant >= retrieved_rel` and remove `max(n_ideal, int(sum(rels)))`, matching Stage 4.1/4.2 behavior).
- **Risk of `git clone` in Colab:** Cloning `main` later could pull future commits, and even checking out `238e0ce` would retrieve the older `src/evaluation/metrics.py` (`e185b67`) rather than the current working-tree version (`7eb831b`).
- **Resolution Applied:** All `12` required `src/` files were frozen directly into `experiments/colab/stage4_3_input_bundle/src/` with SHA-256 verification in `input_checksums.json`, and Cell 1 prioritizes `BUNDLE_ROOT` on `sys.path[0]`.

| Category | File | Size (bytes) | SHA-256 | Matches `HEAD`? |
| :--- | :--- | :---: | :--- | :---: |
| Package Root | `src/__init__.py` | `0` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | Yes |
| Chunking | `src/chunking/__init__.py` | `325` | `e24c717c7909eb086b919bb98c71f4bdb2733dde271e3a71c2c96d72674b000c` | Yes |
| Chunking | `src/chunking/chunker.py` | `9,474` | `800451d2ff43b244d670406554560c4321008d1067b7e6a9c620df6d44344bd0` | Yes |
| Embedding | `src/embeddings/__init__.py` | `319` | `bd649cb2b3cc2b0fa2adf38a2614c37f81da94de27b5dac595ecac7586644d9e` | Yes |
| Embedding | `src/embeddings/embedder.py` | `5,051` | `332d28b1d88c97970fb2e549d30f660b2744cd7f435b2b47429d24084d6ca915` | Yes |
| Dense Retrieval | `src/retrieval/__init__.py` | `552` | `abb4bdfd77a4ad479e3d7ebe7b3e42445f239bbda3f17af9cf893effb14096bf` | Yes |
| Dense Retrieval | `src/retrieval/dense.py` | `4,740` | `6d1e849c68fb4a6594e059e5f88c678882b879597f7fa2e022ad1f231575db6d` | Yes |
| Retrieval (transitive) | `src/retrieval/bm25.py` | `1,971` | `0f43857eb4ed41a404e75257143302e1141292260b4306edf9592c15c5a0e63f` | Yes |
| Retrieval (transitive) | `src/retrieval/hybrid.py` | `3,056` | `4363ce6bb183f8a75475132b237b3a978f2c54cd0f2fbc166b98d2789b51700b` | Yes |
| Retrieval (transitive) | `src/retrieval/reranker.py` | `4,817` | `b58f39e07e666c361120a2673d8e29d2b8e0475199f441b9d4983a067c07c791` | Yes |
| Evaluation | `src/evaluation/__init__.py` | `424` | `8d8d19702db2678c1615201cb2b3e0f228bf2d2b64cea00eb12770272b85cf4e` | Yes |
| Evaluation | `src/evaluation/metrics.py` | `5,341` | `34fc86d1e9391358c814808eea5939edae4b9914e1164e2769638c1a6b3dfa9f` | **No (modified)** |

---

## 3. Python & Dependency Versions

- **Declared Project Requirements ([`requirements.txt`](file:///c:/project/indic-health-qa-eval/requirements.txt)):** `numpy`, `pandas`, `PyMuPDF`, `PyYAML`, `python-dotenv`, `tqdm`, `pytest`, `rank-bm25`, `faiss-cpu`.
- **Notebook Runtime Requirements (Colab):** `Python >= 3.10` (Colab default `3.10`/`3.11`), `torch`, `transformers`, `sentence-transformers`, `faiss-cpu`, `rank-bm25`, `numpy`, `pandas`.
- **Local Workspace Environment Observed:** `Python 3.14.7`, `numpy 2.5.3`, `pandas 3.0.6`, `torch 2.14.1` (`faiss-cpu`, `rank-bm25`, `transformers`, `sentence-transformers` not installed locally).
- **Runtime Import Guard:** Cell 1 explicitly imports and verifies `torch`, `transformers`, `sentence_transformers`, `faiss`, `rank_bm25`, `numpy`, `pandas`, `src.chunking`, `src.embeddings`, `src.retrieval`, and `src.evaluation`, raising a clear `ImportError` listing any missing or broken module.

---

## 4. Validation Results

- **Notebook JSON & Python AST Syntax (`notebooks/stage4_3_neural_dense.ipynb`):** **PASS** (`27,065` bytes, SHA-256 `6ce687b2f04b5b1907c1d4b3c7a23e5e64a6b814dd15885e97f9b17426d44ab9`).
- **Bundle Checksums (`19` files in `input_checksums.json`):** **PASS**.
- **ZIP Integrity (`stage4_3_input_bundle.zip`):** **PASS** (`21` entries, `452,989` bytes, `testzip()` returned `None`).
- **Neural Models Executed:** **None**.
