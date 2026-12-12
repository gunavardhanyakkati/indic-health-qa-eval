# Stage 5 — Real Machine Translation vs. Native Multilingual Retrieval Results

**Frozen Snapshot:** `stage4-v3.1-20261211` (`31` answerable `primary_eval` `base_id` clusters; `124` queries: `31` each for `en`, `hi`, `te`, `hinglish`).  
**Corpus:** [`quality_checked_pages.jsonl`](file:///c:/project/indic-health-qa-eval/data/processed/quality_checked_pages.jsonl) (`sha256=067a0813cbdc5195b869fac555a184238b7cee82c137f144ea94625b90517036`, `529` `fixed_token` `512/64` chunks, `top_k=10`).  
**Translation Artifact:** [`translations_indictrans2_v1.jsonl`](file:///c:/project/indic-health-qa-eval/experiments/results_v4_stage5/translations_indictrans2_v1.jsonl) (`sha256=b5f491cf6e83d5148a7beeffb005f7c16c55de6d1856351a46c33ce12e109ca2`; `ai4bharat/indictrans2-indic-en-dist-200M@d66a2122ad6d28184f3dc3797b652bd80ae3f65f`; Hinglish via `IndicXlit v1.1.3`).  
**Dense Retriever:** `BAAI/bge-m3` pinned to `5617a9f61b028005a4858fdac845db406aefb181`.  
**Stage 4 Parity:** Both `bm25_native` and `bge_m3_native` matched frozen Stage 4 per-query metrics with `max_abs_delta = 0.0 <= 1e-12`.  
**Machine-Readable Findings:** [`stage5_research_findings.json`](file:///c:/project/indic-health-qa-eval/experiments/results_v4_stage5/retrieval_eval/stage5_research_findings.json).

---

## 1. Translation Quality Audit Summary (No Native-Speaker Validation)

All `93` non-English translations (`0` execution failures) were audited against their paired English references (`en` queries are `31` identity pass-through rows):

| Language | Total | PASS | MINOR | FAIL |
| :--- | :---: | :---: | :---: | :---: |
| `hi` | 31 | 25 | 4 | 2 |
| `te` | 31 | 21 | 6 | 4 |
| `hinglish` | 31 | 21 | 4 | 6 |
| **Overall (`93`)** | **93** | **67** | **14** | **12** |

> **Audit Caveat:** Ratings reflect a single-pass semantic audit against paired English reference questions; **no independent native-speaker validation was performed**, and no translations were manually repaired. All `12` `FAIL`-rated rows are retained in the primary end-to-end MT evaluation.

---

## 2. Consolidated Research-Paper Table (Primary Evaluation, `31` Clusters)

All values are observed means with `5,000`-replicate `base_id` cluster-bootstrap 95% CIs (`seed=42`). Under `en`, Native, MT (identity), and Oracle are identical.

### Table 1A — Pooled Scopes (`non_english_93` = `93` Queries; `overall_124` = `124` Queries)

| System | Scope | R@5 [95% CI] | R@10 [95% CI] | MRR [95% CI] | nDCG@10 [95% CI] |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `bm25_native` | `non_english_93` | 0.6667 [0.5376, 0.7849] | 0.7312 [0.6129, 0.8387] | 0.4835 [0.3784, 0.5897] | 0.5283 [0.4267, 0.6283] |
| `bm25_mt` | `non_english_93` | 0.8925 [0.7849, 0.9785] | 0.9247 [0.8387, 0.9892] | 0.7428 [0.6241, 0.8523] | 0.7532 [0.6498, 0.8496] |
| `bm25_oracle` | `non_english_93` | 0.9032 [0.8056, 1.0000] | 0.9677 [0.9032, 1.0000] | 0.8079 [0.6892, 0.9176] | 0.8114 [0.7107, 0.9037] |
| `bge_m3_native` | `non_english_93` | 0.8817 [0.7849, 0.9677] | 0.9247 [0.8280, 1.0000] | 0.7214 [0.6098, 0.8260] | 0.7644 [0.6599, 0.8581] |
| `bge_m3_mt` | `non_english_93` | 0.8925 [0.7742, 0.9892] | 0.9355 [0.8387, 1.0000] | 0.7199 [0.6004, 0.8316] | 0.7663 [0.6599, 0.8643] |
| `bge_m3_oracle` | `non_english_93` | 0.9032 [0.8065, 1.0000] | 0.9355 [0.8387, 1.0000] | 0.7688 [0.6398, 0.8871] | 0.7993 [0.6838, 0.8998] |
| `bm25_native` | `overall_124` | 0.7258 [0.6129, 0.8226] | 0.7903 [0.6935, 0.8790] | 0.5646 [0.4686, 0.6569] | 0.5991 [0.5088, 0.6864] |
| `bm25_mt` | `overall_124` | 0.8952 [0.7903, 0.9839] | 0.9355 [0.8548, 0.9919] | 0.7591 [0.6462, 0.8651] | 0.7677 [0.6685, 0.8598] |
| `bm25_oracle` | `overall_124` | 0.9032 [0.8056, 1.0000] | 0.9677 [0.9032, 1.0000] | 0.8079 [0.6892, 0.9176] | 0.8114 [0.7107, 0.9037] |
| `bge_m3_native` | `overall_124` | 0.8871 [0.7903, 0.9677] | 0.9274 [0.8306, 1.0000] | 0.7333 [0.6201, 0.8376] | 0.7731 [0.6689, 0.8665] |
| `bge_m3_mt` | `overall_124` | 0.8952 [0.7823, 0.9919] | 0.9355 [0.8387, 1.0000] | 0.7321 [0.6121, 0.8437] | 0.7745 [0.6660, 0.8725] |
| `bge_m3_oracle` | `overall_124` | 0.9032 [0.8065, 1.0000] | 0.9355 [0.8387, 1.0000] | 0.7688 [0.6398, 0.8871] | 0.7993 [0.6838, 0.8998] |

### Table 1B — Per-Language R@10 and MRR (`31` Queries per Language)

| System | `en` R@10 / MRR | `hi` R@10 / MRR | `te` R@10 / MRR | `hinglish` R@10 / MRR |
| :--- | :---: | :---: | :---: | :---: |
| `bm25_native` | 0.9677 / 0.8079 | 0.6774 / 0.4137 | 0.5484 / 0.3438 | 0.9677 / 0.6928 |
| `bm25_mt` | 0.9677 / 0.8079 | 0.9677 / 0.7084 | 0.8710 / 0.7591 | 0.9355 / 0.7608 |
| `bm25_oracle` | 0.9677 / 0.8079 | 0.9677 / 0.8079 | 0.9677 / 0.8079 | 0.9677 / 0.8079 |
| `bge_m3_native` | 0.9355 / 0.7688 | 0.9355 / 0.7137 | 0.9355 / 0.7115 | 0.9032 / 0.7392 |
| `bge_m3_mt` | 0.9355 / 0.7688 | 0.9355 / 0.7419 | 0.9355 / 0.7143 | 0.9355 / 0.7035 |
| `bge_m3_oracle` | 0.9355 / 0.7688 | 0.9355 / 0.7688 | 0.9355 / 0.7688 | 0.9355 / 0.7688 |

---

## 3. Key Findings Summary

1. **BM25 MT vs. BM25 Native:** Translating Indic queries into English produces statistically supported improvements across all four metrics in `non_english_93`, `overall_124`, `hi`, and `te`, and persists in the strict `21`-cluster `PASS`/`MINOR` sensitivity analysis.
2. **BGE-M3 MT vs. BGE-M3 Native:** Differences are near zero and statistically inconclusive (`95%` CIs contain `0.0` across all metrics and scopes).
3. **Hinglish Behavior:** `bm25_mt - bm25_native` is statistically inconclusive in both the primary `31`-cluster analysis and the `25`-cluster `PASS`/`MINOR` sensitivity analysis (native Hinglish BM25 already achieves `R@10 = 0.9677` via Romanized English medical terms).
4. **Native Neural vs. Translate-Then-Retrieve (`bge_m3_native - bm25_mt`, `bge_m3_mt - bm25_mt`):** All paired contrasts contain zero; neither statistical superiority nor equivalence is established.
5. **Oracle EN vs. MT:** Statistically supported ranking gains appear in `bge_m3_oracle - bge_m3_mt` (`MRR`, `nDCG@10`) and `bm25_oracle - bm25_mt` (`nDCG@10`) in the primary `31`-cluster population, but become inconclusive in the `21`-cluster `PASS`/`MINOR` sensitivity population.

For full paired bootstrap CIs, sensitivity tables, and methodological caveats, see [`docs/stage5_statistical_analysis.md`](file:///c:/project/indic-health-qa-eval/docs/stage5_statistical_analysis.md).
