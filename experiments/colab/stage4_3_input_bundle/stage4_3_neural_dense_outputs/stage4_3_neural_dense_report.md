# Stage 4.3 — Neural Multilingual Dense Retrieval Report

**Date:** 2026-12-11 17:38 UTC  
**Snapshot:** `stage4-v3.1-20261211` (`questions=9bca7d760b87...`, `manifest=739c6d527f57...`)  
**Corpus:** `quality_checked_pages.jsonl` (`sha256=067a0813cbdc...`)  
**Hardware:** `cuda` (Tesla T4, 14.56 GB VRAM) | `batch_size=32` | `seed=42`

> **Corpus Provenance Note:** Stage 4.1 and Stage 4.2 did not record corpus SHA-256 checksums, so byte-for-byte historical equivalence cannot be established.

> This benchmark is for research evaluation only and is **not** clinically validated.

## 1. Overall Comparison (Native-Language Retrieval, `n = 124`)
| Model / Baseline | R@5 | R@10 | MRR | nDCG@10 |
| :--- | :---: | :---: | :---: | :---: |
| Stage 4.1 BM25 (`rq4_bm25_ft512_native`) | 0.7258 | 0.7903 | 0.5646 | 0.5991 |
| Stage 4.2 Hashing Dense (`hashing-ngram-768`) | 0.3871 | 0.4677 | 0.2640 | 0.3025 |
| `intfloat/multilingual-e5-base` (dim=768) | 0.5565 | 0.6210 | 0.4011 | 0.4456 |
| `BAAI/bge-m3` (dim=1024) | 0.8871 | 0.9274 | 0.7333 | 0.7731 |
| `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` (dim=768) | 0.3468 | 0.4435 | 0.2411 | 0.2746 |

### Upper-Bound Reference (Excluded from Ordinary Rankings)
- **Oracle Paired-English BM25 (`rq3_bm25_ft512_oracle_en`):** R@5=0.9032, R@10=0.9677, MRR=0.8079, nDCG@10=0.8114

## 2. Per-Language Neural Results (`n = 31` per language)
| Model | Language | R@5 | R@10 | MRR | nDCG@10 |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `intfloat/multilingual-e5-base` | `en` | 0.8387 | 0.9355 | 0.6172 | 0.6857 |
| `intfloat/multilingual-e5-base` | `hi` | 0.4839 | 0.6129 | 0.3845 | 0.4361 |
| `intfloat/multilingual-e5-base` | `te` | 0.4194 | 0.4194 | 0.2715 | 0.3009 |
| `intfloat/multilingual-e5-base` | `hinglish` | 0.4839 | 0.5161 | 0.3310 | 0.3595 |
| `BAAI/bge-m3` | `en` | 0.9032 | 0.9355 | 0.7688 | 0.7993 |
| `BAAI/bge-m3` | `hi` | 0.9032 | 0.9355 | 0.7137 | 0.7663 |
| `BAAI/bge-m3` | `te` | 0.9032 | 0.9355 | 0.7097 | 0.7641 |
| `BAAI/bge-m3` | `hinglish` | 0.8387 | 0.9032 | 0.7409 | 0.7629 |
| `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` | `en` | 0.4516 | 0.5806 | 0.3003 | 0.3409 |
| `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` | `hi` | 0.3871 | 0.4516 | 0.2801 | 0.3035 |
| `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` | `te` | 0.2581 | 0.2903 | 0.1597 | 0.1884 |
| `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` | `hinglish` | 0.2903 | 0.4516 | 0.2243 | 0.2657 |
