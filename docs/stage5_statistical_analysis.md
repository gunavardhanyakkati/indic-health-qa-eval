# Stage 5 — Statistical Analysis & Sensitivity Report

**Bootstrap Method:** Paired `base_id` cluster bootstrap (`5,000` replicates, `seed=42`, `95%` percentile CIs `[0.025, 0.975]`, identical sampled cluster indices for both sides of every contrast).  
**Multiple-Comparison Policy:** **No multiple-comparison correction** (e.g., Bonferroni/Holm) is applied to the reported 95% CIs; CIs should be interpreted as unadjusted per-contrast intervals.  
**Source Artifacts:** [`stage5_paired_bootstrap_primary.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v4_stage5/retrieval_eval/stage5_paired_bootstrap_primary.csv), [`stage5_paired_bootstrap_sensitivity_21.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v4_stage5/retrieval_eval/stage5_paired_bootstrap_sensitivity_21.csv), [`stage5_sensitivity_per_language.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v4_stage5/retrieval_eval/stage5_sensitivity_per_language.csv).

---

## 1. Primary Paired Contrasts (`31` Clusters, `non_english_93`)

Retains all `93` non-English queries (including `12` `FAIL`-rated MT translations):

| Contrast | R@5 Diff [95% CI] | R@10 Diff [95% CI] | MRR Diff [95% CI] | nDCG@10 Diff [95% CI] |
| :--- | :---: | :---: | :---: | :---: |
| `bm25_mt - bm25_native` | **+0.2258 [+0.1183, +0.3441]** | **+0.1935 [+0.0968, +0.3011]** | **+0.2593 [+0.1600, +0.3600]** | **+0.2248 [+0.1318, +0.3214]** |
| `bge_m3_mt - bge_m3_native` | +0.0108 [-0.0538, +0.0753] | +0.0108 [+0.0000, +0.0323] | -0.0015 [-0.0538, +0.0483] | +0.0018 [-0.0386, +0.0416] |
| `bm25_oracle - bm25_mt` | +0.0108 [-0.0215, +0.0538] | +0.0430 [+0.0000, +0.0968] | +0.0651 [-0.0065, +0.1462] | **+0.0583 [+0.0011, +0.1234]** |
| `bge_m3_oracle - bge_m3_mt` | +0.0108 [+0.0000, +0.0323] | +0.0000 [+0.0000, +0.0000] | **+0.0489 [+0.0108, +0.0950]** | **+0.0330 [+0.0031, +0.0693]** |
| `bge_m3_native - bm25_mt` | -0.0108 [-0.1075, +0.0860] | +0.0000 [-0.0968, +0.0968] | -0.0213 [-0.1525, +0.1118] | +0.0113 [-0.1019, +0.1218] |
| `bge_m3_mt - bm25_mt` | +0.0000 [-0.0863, +0.0753] | +0.0108 [-0.0860, +0.1075] | -0.0229 [-0.1550, +0.1141] | +0.0131 [-0.1018, +0.1253] |

*Note:* Bold indicates `95%` CI strictly above `0.0` (`positive_improvement`). All other intervals include `0.0` (`inconclusive_contains_zero`); inconclusive intervals **must not** be interpreted as statistical equivalence.

### Interpretation of Oracle EN vs. MT
`Oracle EN` uses the human-authored English question paired by `base_id` (zero gold-answer or evidence leakage). The `Oracle - MT` ranking gaps (`bge_m3_oracle - bge_m3_mt` MRR `+0.0489`, nDCG@10 `+0.0330`; `bm25_oracle - bm25_mt` nDCG@10 `+0.0583`) reflect **both** translation errors (including the `12` `FAIL` queries) **and** lexical/stylistic phrasing differences between human-authored English reference questions and valid machine translations (e.g., `"medications"` vs. `"drugs"` or `"anemia"` vs. `"anaemia"`).

---

## 2. Strict Sensitivity Analysis (`21` Common `PASS`/`MINOR` Clusters)

Excludes all `10` `base_id`s with a `FAIL` rating in any language (`DRTB-002`, `DRTB-007`, `DRTB-010`, `IMM-007`, `IMM-008`, `IMM-009`, `IMM-011`, `WHOA-002`, `WHOA-003`, `WHOT-005`), leaving `21` common `base_id` clusters (`63` non-English queries):

| Contrast (`non_english_93`, `21` clusters) | R@5 Diff [95% CI] | R@10 Diff [95% CI] | MRR Diff [95% CI] | nDCG@10 Diff [95% CI] |
| :--- | :---: | :---: | :---: | :---: |
| `bm25_mt - bm25_native` | **+0.2540 [+0.1270, +0.3810]** | **+0.2222 [+0.1111, +0.3492]** | **+0.2836 [+0.1611, +0.4053]** | **+0.2544 [+0.1396, +0.3759]** |
| `bge_m3_mt - bge_m3_native` | +0.0159 [-0.0794, +0.0952] | +0.0159 [+0.0000, +0.0476] | +0.0235 [-0.0384, +0.0799] | +0.0216 [-0.0260, +0.0687] |
| `bm25_oracle - bm25_mt` | +0.0159 [+0.0000, +0.0476] | +0.0000 [+0.0000, +0.0000] | +0.0444 [-0.0476, +0.1492] | +0.0269 [-0.0441, +0.1075] |
| `bge_m3_oracle - bge_m3_mt` | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0246 [+0.0000, +0.0642] | +0.0158 [+0.0000, +0.0428] |
| `bge_m3_native - bm25_mt` | -0.0476 [-0.1905, +0.0794] | -0.0159 [-0.1587, +0.1270] | -0.0433 [-0.2119, +0.1347] | -0.0158 [-0.1583, +0.1250] |
| `bge_m3_mt - bm25_mt` | -0.0317 [-0.1429, +0.0476] | +0.0000 [-0.1429, +0.1429] | -0.0198 [-0.1912, +0.1548] | +0.0058 [-0.1397, +0.1488] |

---

## 3. Secondary Per-Language Sensitivity (Unpooled `PASS`/`MINOR` Subsets)

Each language is evaluated on its own `PASS`/`MINOR` `base_id`s (`hi=29`, `te=27`, `hinglish=25`); these unbalanced subsets are **not** pooled into an `overall` score:

| Contrast | Language (`n`) | R@5 Diff [95% CI] | R@10 Diff [95% CI] | MRR Diff [95% CI] | nDCG@10 Diff [95% CI] |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `bm25_mt - bm25_native` | `hi` (`29`) | **+0.3103 [+0.1379, +0.4828]** | **+0.3103 [+0.1379, +0.4828]** | **+0.3353 [+0.1988, +0.4762]** | **+0.2965 [+0.1608, +0.4383]** |
| `bm25_mt - bm25_native` | `te` (`27`) | **+0.4815 [+0.2963, +0.6667]** | **+0.4074 [+0.2222, +0.5926]** | **+0.4657 [+0.2957, +0.6358]** | **+0.4236 [+0.2713, +0.5850]** |
| `bm25_mt - bm25_native` | `hinglish` (`25`) | +0.0400 [+0.0000, +0.1200] | +0.0000 [+0.0000, +0.0000] | +0.0987 [-0.0200, +0.2227] | +0.0729 [-0.0240, +0.1701] |
| `bge_m3_mt - bge_m3_native` | `hi` (`29`) | +0.0000 [-0.1034, +0.1034] | +0.0000 [+0.0000, +0.0000] | +0.0301 [-0.0540, +0.1131] | +0.0183 [-0.0429, +0.0766] |
| `bge_m3_mt - bge_m3_native` | `te` (`27`) | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] | +0.0046 [-0.0978, +0.1071] | +0.0168 [-0.0613, +0.0951] |
| `bge_m3_mt - bge_m3_native` | `hinglish` (`25`) | +0.0400 [-0.1200, +0.2000] | +0.0400 [+0.0000, +0.1200] | -0.0330 [-0.1747, +0.1193] | -0.0047 [-0.1182, +0.1248] |
