# Stage 4.3 Revision-Pinned Rerun Report

**Date:** 2026-12-11 18:10 UTC  
**Run Type:** Revision-Pinned Rerun (for Stage 4.4 per-query statistical validation)  
**Snapshot:** `stage4-v3.1-20261211` | **Corpus:** `quality_checked_pages.jsonl` (`sha256=067a0813cbdc...`)  
**Hardware:** `cuda` (Tesla T4, 14.56 GB VRAM) | `batch_size=32` | `seed=42`

> This benchmark is for research evaluation only and is **not** clinically validated.

## 1. Pinned Model Revisions
| Model ID | Pinned HF Commit SHA | Dim | Prefix | Status |
| :--- | :--- | :---: | :--- | :--- |
| `intfloat/multilingual-e5-base` | `d128750597153bb5987e10b1c3493a34e5a4502a` | 768 | `query:/passage:` | success |
| `BAAI/bge-m3` | `5617a9f61b028005a4858fdac845db406aefb181` | 1024 | `none` | success |
| `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` | `4328cf26390c98c5e3c738b4460a05b95f4911f5` | 768 | `none` | success |

## 2. Aggregate Results (Recalculated from `neural_per_query_results.csv`)
| Model | Scope | n | R@5 | R@10 | MRR | nDCG@10 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `intfloat/multilingual-e5-base` | `overall` | 124 | 0.5565 | 0.6210 | 0.4011 | 0.4456 |
| `intfloat/multilingual-e5-base` | `en` | 31 | 0.8387 | 0.9355 | 0.6172 | 0.6857 |
| `intfloat/multilingual-e5-base` | `hi` | 31 | 0.4839 | 0.6129 | 0.3845 | 0.4361 |
| `intfloat/multilingual-e5-base` | `te` | 31 | 0.4194 | 0.4194 | 0.2715 | 0.3009 |
| `intfloat/multilingual-e5-base` | `hinglish` | 31 | 0.4839 | 0.5161 | 0.3310 | 0.3595 |
| `BAAI/bge-m3` | `overall` | 124 | 0.8871 | 0.9274 | 0.7333 | 0.7731 |
| `BAAI/bge-m3` | `en` | 31 | 0.9032 | 0.9355 | 0.7688 | 0.7993 |
| `BAAI/bge-m3` | `hi` | 31 | 0.9032 | 0.9355 | 0.7137 | 0.7663 |
| `BAAI/bge-m3` | `te` | 31 | 0.9032 | 0.9355 | 0.7097 | 0.7641 |
| `BAAI/bge-m3` | `hinglish` | 31 | 0.8387 | 0.9032 | 0.7409 | 0.7629 |
| `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` | `overall` | 124 | 0.3468 | 0.4435 | 0.2411 | 0.2746 |
| `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` | `en` | 31 | 0.4516 | 0.5806 | 0.3003 | 0.3409 |
| `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` | `hi` | 31 | 0.3871 | 0.4516 | 0.2801 | 0.3035 |
| `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` | `te` | 31 | 0.2581 | 0.2903 | 0.1597 | 0.1884 |
| `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` | `hinglish` | 31 | 0.2903 | 0.4516 | 0.2243 | 0.2657 |

## 3. Comparison vs. Original Stage 4.3
- Original Stage 4.3 `neural_dense_results.csv` not found in Colab workspace; compare locally after downloading outputs.
