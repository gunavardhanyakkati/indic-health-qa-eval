# Stage 4 Eligibility Audit Report — `indic-health-qa-eval`

**Audit Date:** 2026-12-11  
**Initial Snapshot Audited:** `stage4-v3.0-20261211` (preserved untouched)  
**Corrected Snapshot Created & Audited:** `stage4-v3.1-20261211` (`data/eval/snapshots/stage4-v3.1-20261211/` and `data/eval/benchmark_eligibility_manifest.jsonl`)

> [!NOTE]
> - `data/eval/questions.jsonl`, `gold_answer` fields, human review logs, and historical AI audit logs were **not** modified.
> - `data/eval/snapshots/stage4-v3.0-20261211/` was preserved intact; `stage4-v3.1-20261211` was created to correct `DRTB-009`'s `exclusion_reason`.

---

## Audit Results (`PASS` / `FAIL`)

| Check | Description | `v3.0` | `v3.1` | Notes |
| :---: | :--- | :---: | :---: | :--- |
| 1 | All 200 records in manifest match frozen `questions.jsonl` | **PASS** | **PASS** | `200 / 200` `question_id`, `base_id`, `question_language`, and `answerable` match. |
| 2 | Exactly 50 unique base IDs, 36 `primary_eval`, 14 `excluded_uncertain` | **PASS** | **PASS** | `50` base IDs (`36` primary = `144` records; `14` excluded = `56` records). |
| 3 | All 4 language variants of every base ID in same group | **PASS** | **PASS** | `0` split base IDs; all 4 variants (`en`, `hi`, `te`, `hinglish`) present. |
| 4 | 36 `primary_eval` IDs verified against EN human decisions & AI audit | **PASS** | **PASS** | `36/36` EN `approved` (`en_reviews.jsonl` + `resolutions.jsonl`) and `108/108` `hi`/`te`/`hinglish` AI-`approved` (Pass 2 + Stage 3.2). |
| 5 | `DRTB-009` exclusion reason reflects permanent discontinuation gap | **FAIL** | **PASS** | `v3.0` used generic `en_human_review_uncertain`. `v3.1` updated to `gold_answer_permanent_discontinuation_not_explicitly_supported_by_evidence`. |
| 6 | All 5 `UNA` IDs (`20` records) marked unanswerable (`answerable: false`) | **PASS** | **PASS** | `UNA-001`–`UNA-005` (`20` records) all have `answerable: false`. |
| 7 | Snapshot SHA-256 checksums match source files & `snapshot_manifest.json` | **PASS** | **PASS** | Verified for `questions.jsonl` (`9bca7d760b877b7f920d57acf667d1588197fe74faa3f90f4aa613fd4b3a7528`) and `v3.1` manifest (`739c6d527f5702a885b5040e9aae780603cc0aacb0e7fce70f179fb3fad73ffc`). |
