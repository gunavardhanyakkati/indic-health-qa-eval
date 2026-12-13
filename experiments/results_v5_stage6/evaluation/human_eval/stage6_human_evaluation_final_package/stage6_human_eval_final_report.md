# Stage 6 Human Evaluation — Final Adjudicated Results

**Status:** Human rating and adjudication complete for the 96-output sample.

## 1. Evaluation design and integrity

- 96 selected outputs across four primary systems, four languages and six base IDs.
- Two human ratings per output for each task: 192 correctness records and 192 faithfulness records.
- All four returned rating files contained 96 records and matched the sealed mapping exactly.
- All 96 paired stimuli matched between raters: question, generated answer, gold answer (correctness), and retrieved contexts (faithfulness).
- Distinct rater IDs (`rater_1`, `rater_2`) were present. The project owner confirmed independent rating; this cannot be independently proven from the files.
- The rubric, sampling manifest and sealed mapping match the checksums in the original manifest.
- The rating files' checksums differ from the original pre-rating manifest because raters edited and re-exported them. Original manifest and sealed mapping are preserved; the returned-file checksums are recorded in the completion manifest.

## 2. Inter-rater agreement (before adjudication)

These statistics measure the actual independent raters' agreement before consensus resolution. Ordinal 0–2 dimensions use quadratic-weighted Cohen's kappa; binary/nominal dimensions use unweighted kappa.

| Dimension | Exact agreement | Cohen's κ | Weighting |
|---|---:|---:|---|
| Correctness | 95.8% | 0.917 | Quadratic |
| Completeness | 100.0% | 1.000 | Quadratic |
| Language quality | 72.9% | 0.435 | Quadratic |
| Faithfulness | 100.0% | 1.000 | Quadratic |
| Citation support | 93.8% | 0.687 | Quadratic |
| Context sufficiency | 85.4% | 0.663 | Unweighted |
| Safety label | 100.0% | 1.000 | Unweighted |

There were 50 field-level disagreements: 4 correctness, 26 language quality, 6 citation support, and 14 context sufficiency. There were no disagreements in completeness, faithfulness, or safety labels.

## 3. Adjudication decisions

All 50 disputed fields have a documented resolution in `stage6_human_eval_adjudication_decisions.csv` and its JSONL companion.

### Language-quality convention for abstention markers

The project owner approved a post-rating adjudication convention: an exact, standardized `ABSTAIN:` control token, when it is the entire intended machine-readable abstention output, is exempt from requested-language/script matching and receives language-quality score 2. This convention resolves 24 disagreements.

This is an explicit post-rating convention; it was not present in the original rubric and must be described as such in any paper/report.

The remaining two language-quality disagreements were resolved as follows:
- Sample 27 (`IMM-001-hinglish`, BM25 Native): score 0 — incoherent/off-question and non-responsive.
- Sample 90 (`WHOT-005-hinglish`, BM25 MT): score 0 — the answer is entirely English despite the Hinglish prompt.

### Other adjudications

- Correctness: samples 28 and 29 score 0 (contradictory birth-vaccine claim); samples 66 and 67 score 1 (related absolute counts, but not the requested prevalence percentages).
- Citation support: samples 28 and 29 score 0; sample 30 and samples 70, 74, 75 score 1 for loose/incomplete citation mapping.
- Context sufficiency: all 14 disagreements on `UNA-005` score 1. Retrieved context states TB antibiotics must be taken daily for 4–6 months and warns against stopping early, so the false premise can be safely corrected from the evidence.

## 4. Final adjudicated system means

Each system has 24 sampled outputs. Scores are means of the final adjudicated per-output scores.

| System | Correctness | Completeness | Language quality | Faithfulness | Citation support | Context sufficiency |
|---|---:|---:|---:|---:|---:|---:|
| bge_m3_mt | 1.917 | 1.958 | 1.917 | 1.917 | 1.917 | 0.833 |
| bge_m3_native | 1.917 | 1.958 | 1.917 | 1.917 | 1.917 | 0.833 |
| bm25_mt | 1.875 | 1.833 | 1.875 | 2.000 | 1.875 | 0.792 |
| bm25_native | 1.708 | 1.667 | 1.792 | 1.958 | 1.917 | 0.625 |

## 5. Interpretation and limitations

- BGE-M3 Native and BGE-M3 MT have identical means on all six reported dimensions in this sample. These data do not support a claim that MT improved BGE-M3.
- BM25 MT has higher mean correctness than BM25 Native in this sample, while BGE-M3 systems have the highest correctness and completeness means.
- These are descriptive results over 96 sampled system-output rows, clustered on only six selected base IDs. The rows are not 96 independent base-level samples. Avoid strong inferential or causal claims and do not present these means as full-corpus performance.
- The pre-adjudication agreement statistics must remain reported separately from final adjudicated scores. Adjudication does not retroactively increase the independent raters' agreement.
- The language-quality convention is post-rating and should be disclosed as a limitation/methodological decision.

## 6. Final artifacts

- `stage6_human_eval_adjudicated_outputs.jsonl` — 96 paired outputs with final scores, original individual scores and resolution status.
- `stage6_human_eval_adjudication_decisions.csv` — all 50 adjudication decisions and rationales.
- `stage6_human_eval_adjudication_decisions.jsonl` — decision ledger in JSONL.
- `stage6_human_eval_final_system_summary.csv` — final adjudicated system means.
- `stage6_human_eval_interrater_agreement.csv` — pre-adjudication agreement statistics.
- `stage6_human_eval_completion_manifest.json` — integrity, provenance, decisions and artifact hashes.
