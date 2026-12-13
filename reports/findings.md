# Key Findings — `indic-health-qa-eval`

**Updated:** 2026-12-13  
**Primary Sources:**
- Stage 4.1–4.3 v3.1 CSVs: [`experiments/results_v3/baseline_results.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/baseline_results.csv), [`dense_results.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/dense/dense_results.csv), [`stage4_3_neural_dense_revision_pinned_outputs/neural_dense_results.csv`](file:///c:/project/indic-health-qa-eval/experiments/colab/stage4_3_input_bundle/stage4_3_neural_dense_revision_pinned_outputs/neural_dense_results.csv)
- Stage 4.5 Paired Cluster Bootstrap: [`experiments/results_v3/validation/paired_cluster_bootstrap/paired_difference_summary.csv`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/validation/paired_cluster_bootstrap/paired_difference_summary.csv) and [`bootstrap_findings.md`](file:///c:/project/indic-health-qa-eval/experiments/results_v3/validation/paired_cluster_bootstrap/bootstrap_findings.md)
- Historical v2 CPU Benchmark (preserved): `experiments/results_v2/benchmark_summary.csv` (`180` queries)

> **Disclaimer:** This benchmark is for research evaluation only and is **not** clinically validated.

---

## 1. Execution Scope & Provenance Distinction

- **Completed on Frozen v3.1 (`31` clusters / `124` answerable + `20` unanswerable queries):**
  - Stage 4.1 BM25 & abstention baselines (`baseline_results.csv`, `abstention_results.csv`).
  - Stage 4.2 `hashing-ngram-768` dense & hybrid baselines (`dense_results.csv`).
  - Stage 4.3 & Revision-Pinned Neural Dense Rerun on Colab T4 GPU (`BAAI/bge-m3` @ `5617a9f6...`, `intfloat/multilingual-e5-base` @ `d1287505...`, `paraphrase-multilingual-mpnet-base-v2` @ `4328cf26...`).
  - Stage 4.4B per-query relevance audit (`0/372` mismatches under binary hit@K `metrics.py`) & Stage 4.5 `5,000`-replicate paired cluster bootstrap.
  - Stage 5 Real MT (`ai4bharat/indictrans2-indic-en-dist-200M` + `IndicXlit v1.1.3`) vs. Native retrieval (`stage5_bm25_per_query.csv`, `stage5_bge_m3_per_query.csv`, `0.0 <= 1e-12` Stage 4 parity).
  - Stage 6 controlled RAG generation (`google/gemma-2-9b-it@11c9b309...`, `587` unique calls / `684` condition rows; failed `hi`/`te` `0.85` script-consistency pilot gate at `0.6667 < 0.85`), Tier-1 automated eval (`684` rows; no 31-cluster paired-bootstrap CIs yet), and `96`-output double-rater adjudicated human evaluation (`6` `base_id` clusters).
- **Pending Work (Not Yet Executed):**
  - Neural cross-encoder reranking (`BAAI/bge-reranker-v2-m3`) on v3.1.
  - `31`-cluster paired-bootstrap confidence intervals for Stage 6 Tier-1 automated metrics.
  - Independent native-speaker validation of the `150` non-English benchmark questions (`hi`, `te`, `hinglish`).
- **Human Validation & Corpus Limitations (Explicit):**
  - All `200` records in `data/eval/questions.jsonl` retain `review_status: "pending_human_validation"`. Only `en` (`50/50`) has single-reviewer screening (`36` approved, `14` uncertain; `0` independently verified by >=2 reviewers); `hi`, `te`, and `hinglish` have `0/50` human reviews.
  - `DOC-002` (Studocu-labelled PDF) remains unverified against an official government source and is excluded from v3.1 `primary_eval`.

---

## 2. Verified Findings by Research Question

### RQ1: Chunking Strategies (`fixed_token`, `recursive_char`, `sentence`)
- In v3.1 BM25 (`experiments/results_v3/baseline_results.csv`), `fixed_token` `512/64` (`R@10=0.7903`, `MRR=0.5646`, `nDCG@10=0.5991`), `256/32` (`R@10=0.8145`, `MRR=0.5339`, `nDCG@10=0.4544`), `1024/128` (`R@10=0.7742`, `MRR=0.5691`, `nDCG@10=0.6043`), `recursive_char 1000` (`R@10=0.7823`), and `sentence 1000` (`R@10=0.7903`, `MRR=0.5761`) perform similarly in `R@10`, while `512/64` and `1024/128` yield higher corpus-normalized `nDCG@10` than `256/32` or `1000`-char splitters. (Historical v2 `hashing-ngram-768` chunking ablations on `180` queries are preserved in `experiments/results_v2/benchmark_summary.csv`.)

### RQ2 & Stage 4.5: Multilingual Neural Dense Retrieval vs. BM25 (`v3.1`, `31` Clusters / `124` Queries)
- **`BAAI/bge-m3` outperforms BM25 across all four overall metrics**, with all 95% paired cluster bootstrap CIs excluding zero:
  - `ΔR@5 = +0.1613` [`+0.0645`, `+0.2581`] (`0.8871` vs. `0.7258`)
  - `ΔR@10 = +0.1371` [`+0.0242`, `+0.2500`] (`0.9274` vs. `0.7903`)
  - `ΔMRR = +0.1687` [`+0.0539`, `+0.2833`] (`0.7333` vs. `0.5646`)
  - `ΔnDCG@10 = +0.1740` [`+0.0732`, `+0.2742`] (`0.7731` vs. `0.5991`)
- **Gains concentrate in Hindi and Telugu (exploratory):**
  - **Hindi (`n=31`):** `ΔR@10 = +0.2581` [`+0.0968`, `+0.4516`], `ΔMRR = +0.3000` [`+0.1178`, `+0.4745`], `ΔnDCG@10 = +0.3001` [`+0.1359`, `+0.4571`].
  - **Telugu (`n=31`):** `ΔR@10 = +0.3871` [`+0.2258`, `+0.5806`], `ΔMRR = +0.3659` [`+0.2005`, `+0.5358`], `ΔnDCG@10 = +0.3825` [`+0.2285`, `+0.5429`].
- **English and Hinglish comparisons are inconclusive:** For `BAAI/bge-m3` vs. BM25 on `en` (`ΔR@10 = -0.0323` [`-0.1298`, `+0.0645`]) and `hinglish` (`ΔR@10 = -0.0645` [`-0.1935`, `+0.0645`]), all paired 95% CIs include zero (not proof of equivalence).
- **`intfloat/multilingual-e5-base` and `paraphrase-multilingual-mpnet-base-v2` underperform BM25 overall:** All four overall paired 95% CIs lie entirely below zero (E5 `ΔR@10 = -0.1694` [`-0.2661`, `-0.0645`]; MPNet `ΔR@10 = -0.3468` [`-0.5081`, `-0.1774`]), with sharp drops on `hinglish` (`-0.4516` and `-0.5161` R@10).

### RQ3: Native Multilingual Retrieval vs. Real MT & Oracle Paired-English Upper Bound (`v3.1`)
- **`Oracle EN` (non-deployable upper bound):** `rq3_bm25_ft512_oracle_en` reaches `R@10=0.9677`, `MRR=0.8079`, `nDCG@10=0.8114` (`124` queries).
- **Stage 5 Real MT (`IndicTrans2` + `IndicXlit v1.1.3`, `non_english_93`):** Translating Indic queries yields statistically supported gains for BM25 (`bm25_mt - bm25_native`: `ΔR@10=+0.1935 [+0.0968, +0.3011]`, `ΔMRR=+0.2593 [+0.1600, +0.3600]`), persisting in the `21`-cluster `PASS`/`MINOR` sensitivity analysis (`ΔR@10=+0.2222 [+0.1111, +0.3492]`). In contrast, `bge_m3_mt - bge_m3_native` is inconclusive (`ΔR@10=+0.0108 [+0.0000, +0.0323]`, `ΔMRR=-0.0015 [-0.0538, +0.0483]`). `Oracle EN - MT` ranking gaps (`bge_m3_oracle - bge_m3_mt` `ΔMRR=+0.0489 [+0.0108, +0.0950]`) reflect both the `12` `FAIL` translations and valid phrasing differences.

### RQ4: Sparse, Hashing Dense, Hybrid, and Reranked Baselines (`v3.1`)
- Among CPU-only baselines (`stage4-v3.1-20261211`), native `BM25Okapi` (`R@10=0.7903`) outperforms `hashing-ngram-768` (`0.4677`), `hybrid_rrf` (`0.6855`), `hybrid_weighted` (`0.7419`), and `hybrid_rrf_rerank` (`0.6935`), because `hashing-ngram-768` fails on `hi` (`0.1613`) and `te` (`0.2581`).

### RQ5: Latency, Cost & Abstention (`v3.1` & Pending Work)
- Neural dense retrieval on Colab T4 GPU averaged `17.9–23.3 ms/query` (`batch_size=32`); CPU BM25/hashing ran in `< 4 ms/query` at `\$0.00` API cost.
- On the `20` v3.1 unanswerable queries (`UNA-001`–`UNA-005` under `oracle_paired_en`), `extractive-guarded-baseline` achieved `1.0000` abstention accuracy / `0.0000` unsafe claim rate vs. `0.2000` / `0.2000` for `extractive-safe-baseline`.

### Stage 6 Human Evaluation (`96` Outputs, `6` `base_id` Clusters, Descriptive)
- **BGE-M3 Native vs. BGE-M3 MT parity:** Both systems achieved identical final adjudicated means across all six dimensions (`1.917` correctness, `1.958` completeness, `1.917` language quality, `1.917` faithfulness, `1.917` citation support, `0.833` context sufficiency), providing no evidence that MT improved BGE-M3 in this sample.
- **BM25 MT vs. BM25 Native:** In this `96`-output sample, `bm25_mt` has higher descriptive correctness (`1.875` vs. `1.708`), completeness (`1.833` vs. `1.667`), and context sufficiency (`0.792` vs. `0.625`) means than `bm25_native` (a descriptive sample observation, not proof of a general causal improvement). `bge_m3_native` and `bge_m3_mt` have the highest correctness and completeness means (`1.917` and `1.958`).
- **Agreement, Pilot & Statistical Limitations:** Pre-adjudication agreement was high for completeness/faithfulness/safety ($\kappa = 1.000$) and correctness ($\kappa = 0.917$), and lower for language quality ($\kappa = 0.435$, driven by `24` `ABSTAIN:` disagreements resolved via a post-rating exemption convention not in the original rubric). `google/gemma-2-9b-it` was used despite failing the pre-approved `hi`/`te` script-consistency pilot gate (`0.6667 < 0.85`). Because the `96` outputs are clustered over only `6` `base_id`s, and Stage 6 Tier-1 automated metrics (`684` rows) do not yet have `31`-cluster paired-bootstrap CIs, no statistically significant differences between systems are claimed in Stage 6. See [stage6_human_eval_final_report.md](file:///c:/project/indic-health-qa-eval/reports/stage6_human_evaluation/stage6_human_eval_final_report.md).
