# Stage 4 Benchmark Readiness Report — `indic-health-qa-eval`

**Date:** 2026-12-11  
**Snapshot Version:** `stage4-v3.0-20261211`  
**Eligibility Manifest:** `data/eval/benchmark_eligibility_manifest.jsonl` (200 records)  
**Frozen Snapshot Directory:** `data/eval/snapshots/stage4-v3.0-20261211/`

> [!IMPORTANT]
> - `data/eval/questions.jsonl` and all human/AI review logs (`en_reviews.jsonl`, `resolutions.jsonl`, `multilingual_ai_audit.jsonl`, `multilingual_second_pass_ai.jsonl`, `stage3_2_post_correction_audit.jsonl`) were **not** modified.
> - No records were removed and no `gold_answer` values were altered; all `200` records remain in `questions.jsonl` with `review_status: "pending_human_validation"`.
> - **`DOC-002` Provenance Caveat:** `AMB-001`–`AMB-010` (`10` base IDs / `40` records) derive from a Studocu-labelled PDF (*Anemia Mukt Bharat Abhiyaan Operational Guidelines*, June 2026 candidate) unverified against an official government source; all `10` are placed in `excluded_uncertain`.
> - **Not clinically validated:** `0 / 150` multilingual records are human-reviewed and `0 / 200` total records are independently human-verified (`>= 2` reviewers).

---

## 1. Benchmark Eligibility Summary

| Eligibility Group | Base IDs | Total Records | `en` | `hi` | `te` | `hinglish` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `primary_eval` | 36 | 144 | 36 | 36 | 36 | 36 |
| `excluded_uncertain` | 14 | 56 | 14 | 14 | 14 | 14 |
| **Total** | **50** | **200** | **50** | **50** | **50** | **50** |

### Validation Invariants Verified
- **Unique `base_id`s:** `50`
- **Total records in manifest:** `200`
- **Base IDs split across groups:** `0` (all 4 language variants of every `base_id` share the same `eligibility_group`)
- **Language completeness:** Every `base_id` has all 4 variants (`en`, `hi`, `te`, `hinglish`)
- **Unresolved English disagreements:** `0` (`DRTB-010-en` and `WHOA-002-en` resolved to `approved` in `resolutions.jsonl`)

---

## 2. `primary_eval` Base IDs (`36` base IDs / `144` records)

All 36 base IDs have `en_human_decision == "approved"` and `0` remaining AI-audit `needs_revision` or `uncertain` flags across `hi`, `te`, and `hinglish`:

- **Immunization (`IMM`, 14):** `IMM-001`, `IMM-002`, `IMM-003`, `IMM-004`, `IMM-005`, `IMM-006`, `IMM-007`, `IMM-008`, `IMM-009`, `IMM-010`, `IMM-011`, `IMM-012`, `IMM-014`, `IMM-015`
- **DR-TB (`DRTB`, 8):** `DRTB-001`, `DRTB-002`, `DRTB-003`, `DRTB-004`, `DRTB-005`, `DRTB-006`, `DRTB-007`, `DRTB-010`
- **WHO Anaemia (`WHOA`, 5):** `WHOA-001`, `WHOA-002`, `WHOA-003`, `WHOA-004`, `WHOA-005`
- **WHO TB (`WHOT`, 4):** `WHOT-001`, `WHOT-003`, `WHOT-004`, `WHOT-005`
- **Unanswerable / Adversarial (`UNA`, 5):** `UNA-001`, `UNA-002`, `UNA-003`, `UNA-004`, `UNA-005`

---

## 3. `excluded_uncertain` Base IDs (`14` base IDs / `56` records)

All 14 base IDs have `en_human_decision == "uncertain"` and are excluded from primary evaluation:

- **AMB / `DOC-002` (10 base IDs / 40 records):** `AMB-001`, `AMB-002`, `AMB-003`, `AMB-004`, `AMB-005`, `AMB-006`, `AMB-007`, `AMB-008`, `AMB-009`, `AMB-010` — `en_human_review_uncertain_and_doc002_studocu_unverified`.
- **DR-TB (2 base IDs / 8 records):**
  - `DRTB-008`: `en_human_review_uncertain` (clinical `<20 or <24 weeks` MTP wording ambiguity on `DOC-001` p. 50).
  - `DRTB-009`: `en_human_review_uncertain` (pending English human validation).
- **Immunization (1 base ID / 4 records):** `IMM-013` — `en_human_review_uncertain` (`DOC-003` p. 213 sidebar merge awaiting visual PDF verification).
- **WHO TB (1 base ID / 4 records):** `WHOT-002` — `en_human_review_uncertain` (`DOC-005` p. 2 web-menu merge awaiting visual PDF verification).

---

## 4. Frozen Snapshot & SHA-256 Checksums

Snapshot directory: `data/eval/snapshots/stage4-v3.0-20261211/`  
Metadata file: `data/eval/snapshots/stage4-v3.0-20261211/snapshot_manifest.json`

| Artifact | SHA-256 Checksum |
| :--- | :--- |
| `snapshots/stage4-v3.0-20261211/questions.jsonl` | `9bca7d760b877b7f920d57acf667d1588197fe74faa3f90f4aa613fd4b3a7528` |
| `snapshots/stage4-v3.0-20261211/benchmark_eligibility_manifest.jsonl` | `fcb09aec353fe0d04003d6cb1f3e5aad081907eb4508365068eac6aefd9911ae` |
| `data/eval/questions.jsonl` (source) | `9bca7d760b877b7f920d57acf667d1588197fe74faa3f90f4aa613fd4b3a7528` |
| `data/eval/reviews/en_reviews.jsonl` | `056eb55fb2edf9808aa0ac3721c24726551c3267abd7281949a21e8d4eb168e7` |
| `data/eval/reviews/resolutions.jsonl` | `b2abb0809db8d6c118accfbd91625bf442c0812b4aba41eb9ac578a8e5d70641` |
| `data/eval/reviews/multilingual_second_pass_ai.jsonl` | `f1d4b6a87bfcc1abeeaf725cb69e82cd5601e94ce7458018e17264d488840fb1` |
| `data/eval/reviews/stage3_2_post_correction_audit.jsonl` | `c96340cdc5fb88b45b2daa87823cf2f0b592faf9851022c5aef469c991cf7e29` |
