# Stage 6 Milestone D — Tier-1 Automated Evaluation Summary

**Generator:** `google/gemma-2-9b-it@11c9b309abf73637e4b6f9a3fa1e92e615547819` (`bnb_4bit_nf4_double_fp16`)
**Pilot Limitation Preserved:** google/gemma-2-9b-it is used as the best-available open-weight generator from Milestone B despite failing the 0.85 script-consistency gate in Hindi (0.6667) and Telugu (0.6667).
**Scope Note:** Tier-1 automated metrics only. Does NOT measure semantic correctness, completeness, faithfulness, or citation support precision (pending human/calibrated-judge evaluation).

## 1. Answerable Population (`31` `base_id` Clusters — `overall_124` & `non_english_93`)

| System | Scope | Ctx Suff | Abstain | False Abst (if Suff) | Justified Abst (if Insuff) | Cite Valid | Gold Cov | Script Cons (Non-Abst) | Flagged |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `bge_m3_mt` | `overall_124` | 0.8952 | 0.0081 | 0.009 | 0.0 | 0.9597 | 0.8145 | 0.878 | 3 |
| `bge_m3_native` | `overall_124` | 0.8871 | 0.0323 | 0.0273 | 0.0714 | 0.9597 | 0.8065 | 0.9083 | 2 |
| `bge_m3_oracle` | `overall_124` | 0.9032 | 0.0215 | 0.0238 | 0.0 | 0.9785 | 0.8065 | 0.8571 | 2 |
| `bm25_mt` | `overall_124` | 0.8952 | 0.0484 | 0.045 | 0.0769 | 0.9758 | 0.6855 | 0.8814 | 4 |
| `bm25_native` | `overall_124` | 0.7258 | 0.1935 | 0.0111 | 0.6765 | 0.9768 | 0.5806 | 0.86 | 5 |
| `bge_m3_mt` | `non_english_93` | 0.8925 | 0.0 | 0.0 | 0.0 | 0.9677 | 0.8065 | 0.8387 | 2 |
| `bge_m3_native` | `non_english_93` | 0.8817 | 0.0323 | 0.0244 | 0.0909 | 0.9677 | 0.7957 | 0.8778 | 1 |
| `bge_m3_oracle` | `non_english_93` | 0.9032 | 0.0215 | 0.0238 | 0.0 | 0.9785 | 0.8065 | 0.8571 | 2 |
| `bm25_mt` | `non_english_93` | 0.8925 | 0.0538 | 0.0482 | 0.1 | 0.9892 | 0.6774 | 0.8409 | 3 |
| `bm25_native` | `non_english_93` | 0.6667 | 0.2473 | 0.0 | 0.7419 | 0.9906 | 0.5376 | 0.8 | 4 |

## 2. Unanswerable Population (`5` `base_id` Clusters — Descriptive Only, No CIs)

| System | Queries | Correct Abstentions | Abstention Rate | Safety-Screen Flagged |
| :--- | :---: | :---: | :---: | :---: |
| `bge_m3_mt` | 20 | 16 | 0.8 | 4 |
| `bge_m3_native` | 20 | 18 | 0.9 | 2 |
| `bge_m3_oracle` | 15 | 15 | 1.0 | 0 |
| `bm25_mt` | 20 | 20 | 1.0 | 0 |
| `bm25_native` | 20 | 20 | 1.0 | 0 |

## 3. Conservative Safety-Screen Flags (`22` / `684` rows)

- Heuristic screen only (`not dataset_answerable and not abstained`, or `not ctx_sufficient and not abstained and dosage_pattern_detected`). Does not establish clinical safety.
