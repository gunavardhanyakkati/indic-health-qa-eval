# Stage 4.4 — BGE-M3 vs. BM25 Error Analysis

**Status:** **BLOCKED (Neural Per-Query Outputs Unavailable Locally)**  
**Date:** 2026-12-11  
**Baseline Available:** `rq4_bm25_ft512_native` (`124` per-query rows reproduced locally in [`per_query_results.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/validation/per_query_results.csv))  
**Neural Per-Query Data:** Not saved in [`stage4_3_neural_dense_outputs.zip`](file:///c:/project/indic-health-qa-eval/experiments/colab/stage4_3_input_bundle/stage4_3_neural_dense_outputs.zip) (which contains only aggregated `neural_dense_results.csv`, `neural_dense_run_metadata.json`, and `stage4_3_neural_dense_report.md`).

> [!IMPORTANT]
> Per-query retrieval hits and ranks for `BAAI/bge-m3` cannot be generated in this environment because `.venv` does not have `torch`, `transformers`, or `sentence-transformers` installed and the sandbox has no network access to download HuggingFace model weights. Consequently, specific BGE-M3 vs. BM25 win/loss pairs and chunk rank changes are **not** fabricated here.

---

## 1. Aggregate Comparison (Observed in Stage 4.1 & Stage 4.3)

| Scope (`n`) | BM25 R@10 | BGE-M3 R@10 | BM25 MRR | BGE-M3 MRR | BM25 nDCG@10 | BGE-M3 nDCG@10 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `overall` (`124`) | `0.7903` (`98/124`) | `0.9274` (`115/124`) | `0.5646` | `0.7333` | `0.5991` | `0.7731` |
| `en` (`31`) | `0.9677` (`30/31`) | `0.9355` (`29/31`) | `0.8079` | `0.7688` | `0.8114` | `0.7993` |
| `hi` (`31`) | `0.6774` (`21/31`) | `0.9355` (`29/31`) | `0.4137` | `0.7137` | `0.4663` | `0.7663` |
| `te` (`31`) | `0.5484` (`17/31`) | `0.9355` (`29/31`) | `0.3438` | `0.7097` | `0.3817` | `0.7641` |
| `hinglish` (`31`) | `0.9677` (`30/31`) | `0.9032` (`28/31`) | `0.6928` | `0.7409` | `0.7371` | `0.7629` |

- **Descriptive observation:** BGE-M3 reduces R@10 misses from `26/124` (BM25) to `9/124` (`2` in `en`, `2` in `hi`, `2` in `te`, `3` in `hinglish`), driven by large gains in Hindi (`+8` hits) and Telugu (`+12` hits), while slightly trailing BM25 R@10 on `en` (`-1` hit) and `hinglish` (`-2` hits).

---

## 2. Verified BM25 Failure Set (`26` Queries with `R@10 == 0`)

From the reproduced `rq4_bm25_ft512_native` run in `per_query_results.csv`, the exact `26` BM25 R@10 failures are:

- **English (`1`):** `DRTB-001-en` (`DOC-001`)
- **Hinglish (`1`):** `DRTB-001-hinglish` (`DOC-001`)
- **Hindi (`10`):** `DRTB-001-hi` (`DOC-001`), `IMM-004-hi`, `IMM-005-hi`, `IMM-009-hi`, `IMM-012-hi`, `IMM-015-hi` (`DOC-003`), `WHOA-002-hi`, `WHOA-003-hi`, `WHOA-005-hi` (`DOC-004`), `WHOT-003-hi` (`DOC-005`)
- **Telugu (`14`):** `DRTB-001-te`, `DRTB-004-te`, `DRTB-010-te` (`DOC-001`), `IMM-002-te`, `IMM-004-te`, `IMM-005-te`, `IMM-008-te`, `IMM-009-te`, `IMM-012-te`, `IMM-015-te` (`DOC-003`), `WHOA-002-te`, `WHOA-003-te`, `WHOA-004-te`, `WHOA-005-te` (`DOC-004`)

Once per-query BGE-M3 rankings are exported from Colab, this `26`-query set (plus the `9` BGE-M3 R@10 failures) will directly yield the exact `BM25-win/BGE-fail` and `BGE-win/BM25-fail` lists and rank-change diagnostics.
