# Stage 3 Consolidated Multilingual Dataset Validation Report — `indic-health-qa-eval`

**Report Date:** 2026-12-11  
**Dataset:** `data/eval/questions.jsonl` (200 records across 50 `base_id`s)  
**Reconciled Sources:** `data/eval/questions.jsonl`, `data/eval/reviews/en_reviews.jsonl`, `data/eval/reviews/resolutions.jsonl`, `data/eval/reviews/multilingual_ai_audit.jsonl`, `data/eval/reviews/multilingual_second_pass_ai.jsonl`, `data/eval/reviews/stage3_2_post_correction_audit.jsonl`, `reports/human_validation_status.md`, `reports/stage3_1_translation_correction_log.md`, `reports/stage3_2_translation_correction_log.md`, `reports/multilingual_exception_review.md`.

> [!WARNING]
> - **AI-assisted multilingual validation only:** `0 / 150` multilingual records have been human-reviewed, and `0 / 200` total records are independently human-verified (`>= 2` distinct reviewers).
> - All `200` records in `data/eval/questions.jsonl` retain `review_status: "pending_human_validation"`.
> - **Not clinically validated:** This benchmark is strictly for research evaluation.
> - **`DOC-002` provenance caveat:** `AMB-001`–`AMB-010` (`10` base questions / `40` language records) derive from a Studocu-labelled *Anemia Mukt Bharat Abhiyaan Operational Guidelines* (June 2026 candidate) PDF and remain unverified against an official government source.

---

## 1. Overall Coverage

| Language | Total Records | Answerable (`True`) | Unanswerable (`False`) | Human-Reviewed | AI-Audited (Pass 1 & 2) | Independently Human-Verified |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `en` (Base) | 50 | 45 | 5 | 50 | — | 0 |
| `hi` | 50 | 45 | 5 | 0 | 50 | 0 |
| `te` | 50 | 45 | 5 | 0 | 50 | 0 |
| `hinglish` | 50 | 45 | 5 | 0 | 50 | 0 |
| **Total** | **200** | **180** | **20** | **50** | **150** | **0** |

---

## 2. First-Pass AI Audit (`multilingual_ai_audit.jsonl`)

Historical baseline prior to Stage 3.1 and Stage 3.2 corrections (`150` records, `reviewer_type: "ai"`):

| Language | Total | Approved (AI) | Needs Revision | Uncertain |
| :--- | :---: | :---: | :---: | :---: |
| `hi` | 50 | 41 | 5 | 4 |
| `te` | 50 | 41 | 2 | 7 |
| `hinglish` | 50 | 45 | 2 | 3 |
| **Total** | **150** | **127** | **9** | **14** |

- **Original `needs_revision` (9):** `IMM-007-hi`, `IMM-015-te`, `DRTB-004-hi`, `AMB-002-hi`, `AMB-004-hi`, `WHOA-002-hi`, `WHOA-002-te`, `WHOA-002-hinglish`, `WHOA-005-hinglish` (covering medical terminology collisions/errors, Stage 2 semantic drift on `WHOA-002`, and inserted `'ek saath'` premise on `WHOA-005-hinglish`).
- **Original `uncertain` (14):** `IMM-003-te`, `IMM-007-te`, `IMM-007-hinglish`, `IMM-009-hi`, `IMM-009-te`, `IMM-009-hinglish`, `DRTB-006-te`, `DRTB-008-hi`, `DRTB-008-te`, `DRTB-008-hinglish`, `AMB-005-hi`, `AMB-007-te`, `WHOA-005-hi`, `UNA-001-te`.

---

## 3. Second-Pass AI Audit (`multilingual_second_pass_ai.jsonl`)

Conducted after Stage 3.1 corrections and prior to Stage 3.2 corrections (`150` records, `audit_pass: "second_pass"`):

| Language | Total | Approved (AI) | Needs Revision | Uncertain |
| :--- | :---: | :---: | :---: | :---: |
| `hi` | 50 | 47 | 0 | 3 |
| `te` | 50 | 45 | 0 | 5 |
| `hinglish` | 50 | 48 | 1 | 1 |
| **Total** | **150** | **140** | **1** | **9** |

- **Cleared from Pass 1 `uncertain` to AI `approved` (5):** `IMM-007-te`, `IMM-007-hinglish`, `IMM-009-hi`, `IMM-009-te`, `IMM-009-hinglish` (re-verified that translations accurately elicit the Stage 2 `gold_answer`; all 5 still carry `translation_re_review_required: true` for human sign-off).
- **Newly detected `needs_revision` (1):** `AMB-003-hinglish` (missed in Pass 1; omitted `'prophylactic'` and leaked `'Pink'` from `gold_answer` into the question).
- **Persisting `uncertain` (9):** `DRTB-008-hi/te/hinglish` (3, upstream clinical ambiguity) and `IMM-003-te`, `DRTB-006-te`, `AMB-005-hi`, `AMB-007-te`, `WHOA-005-hi`, `UNA-001-te` (6, linguistic/terminology caveats).

---

## 4. Translation Corrections (16 Unique Multilingual Records)

Stage 3.1 (`9` records) and Stage 3.2 (`7` records) are **completely disjoint** (`0` overlap), yielding **16 unique `question` updates** in `data/eval/questions.jsonl` (only `question` modified; `gold_answer` and `review_status` unchanged):

### Stage 3.1 Corrections (9 records — Backup: `data/eval/questions_stage2_pre_translation_fix.jsonl`)
1. `IMM-007-hi`: Replaced `'पूर्ण टीकाकरण'` with `'कंप्लीट इम्यूनाइजेशन'` to avoid colliding with Full Immunization (`IMM-006-hi`).
2. `IMM-015-te`: Replaced `'శిశువుకు'` (*infant*) with `'పిల్లలకు'` (*child*, 1–5 yrs) and `'ఇవ్వకూడదు'` (*must not be given*) with `'వదిలివేయాలి'` (*omitted*).
3. `DRTB-004-hi`: Replaced `'मतभेद'` (*disagreement*) with `'निषेध'` (*contraindications*).
4. `AMB-002-hi`: Restored `'सिरप'` (*syrup*) and replaced `'नियम'` with `'उपचार-पद्धति (regimen)'`.
5. `AMB-004-hi`: Replaced `'नियम'` with `'खुराक व्यवस्था (regimen)'`.
6. `WHOA-002-hi`: Expanded to cover both common/non-specific and severe anaemia symptoms per Stage 2 `WHOA-002-en`.
7. `WHOA-002-te`: Expanded to cover both common/non-specific and severe anaemia symptoms per Stage 2 `WHOA-002-en`.
8. `WHOA-002-hinglish`: Expanded to distinguish common/non-specific and severe anaemia symptoms per Stage 2 `WHOA-002-en`.
9. `WHOA-005-hinglish`: Removed inserted `'ek saath'` (*taking together*) absent from English.

### Stage 3.2 Corrections (7 records — Backup: `data/eval/questions_stage3_2_pre_exception_fix.jsonl`)
1. `IMM-003-te`: Replaced literal calque `'నిర్వహించాలి'` with natural `'లో ఉష్ణోగ్రతను ఏ పరిధిలో ఉంచాలి?'`.
2. `DRTB-006-te`: Clarified `'అసహనం'` to `'మందు అసహనం (intolerance)'`.
3. `AMB-003-hinglish`: Removed `'Pink'` answer leakage and restored `'prophylactic'`.
4. `AMB-005-hi`: Restored program identifier `'Red-IFA'` (replacing literal `'लाल IFA'`).
5. `AMB-007-te`: Replaced `'సాధారణం'` (*normal*) with `'అనీమియా లేని స్థితి (non-anemic)'`.
6. `WHOA-005-hi`: Replaced `'की खुराक'` (*dose*) with `'सप्लीमेंट'` (*supplements*).
7. `UNA-001-te`: Replaced `'ప్లేట్‌లెట్ మార్పిడి'` with `'ప్లేట్‌లెట్ ట్రాన్స్‌ఫ్యూజన్ (రక్తమార్పిడి)'`.

---

## 5. Post-Correction Verification (`stage3_2_post_correction_audit.jsonl`)

- **Scope:** All `7 / 7` Stage 3.2 corrected records (`IMM-003-te`, `DRTB-006-te`, `AMB-003-hinglish`, `AMB-005-hi`, `AMB-007-te`, `WHOA-005-hi`, `UNA-001-te`).
- **Results:** `7 / 7` AI-`approved`, `7 / 7` prior issues verified resolved, `0` remaining translation issues detected by AI.
- **Limitation:** `independently_human_verified: false` for all 7 records; native-speaker human verification has not yet occurred.

---

## 6. Outstanding Exceptions & Current Effective AI State

Combining Pass 2 (`150` records) with the Stage 3.2 post-correction audit (`7` updated records):

| Language | Total | Current Effective AI `approved` | Current Effective AI `needs_revision` | Current Effective AI `uncertain` |
| :--- | :---: | :---: | :---: | :---: |
| `hi` | 50 | 49 | 0 | 1 |
| `te` | 50 | 49 | 0 | 1 |
| `hinglish` | 50 | 49 | 0 | 1 |
| **Total** | **150** | **147** | **0** | **3** |

- **Resolved (Translation-Level):** All `9` Stage 3.1 issues and all `7` Stage 3.2 issues (`16 / 16`) are resolved at the AI-audit level.
- **Unresolved (`3` records — Upstream Clinical Ambiguity, NOT Translation Errors):**
  - `DRTB-008-hi`, `DRTB-008-te`, `DRTB-008-hinglish` accurately translate `DRTB-008-en`, but remain `uncertain` because `DRTB-008-en` itself is `uncertain` pending clinical review of `"<20 or <24 weeks"` MTP wording in `DOC-001` p. 50.

---

## 7. Validation Integrity & Reconciled Discrepancies

- **English Human Review (`en_reviews.jsonl` + `resolutions.jsonl`):** `50 / 50` base questions reviewed (`36` `approved`, `14` `uncertain`, `0` `needs_revision`, `0` unresolved disagreements after resolving `DRTB-010-en` and `WHOA-002-en` to `approved`).
- **Multilingual Human Review:** `0 / 150` human-reviewed; `0 / 200` independently human-verified (`>= 2` reviewers).
- **Translation Re-Review Flags:** `12` records in `questions.jsonl` still carry `translation_re_review_required: true` (`IMM-007`, `IMM-009`, `DRTB-008`, `WHOA-002` × `hi`/`te`/`hinglish`).
- **Reconciled Report Discrepancy:** `reports/multilingual_ai_validation_report.md` (line 9) states English human review covered `48 / 50` (`32 approved, 16 uncertain`, missing `IMM-003` and `IMM-004`). Direct reconciliation of `en_reviews.jsonl` + `resolutions.jsonl` + `human_validation_status.md` confirms English review is now `50 / 50` (`36 approved, 14 uncertain`, `0` unresolved disagreements).
- **Provenance & Clinical Caveats:** `DOC-002` (`AMB-001`–`AMB-010`) remains unverified against an official government PDF; no record is clinically validated.

---

## 8. Methodology, Limitations & Final Recommendations

- **Methodology & Limitations:** All multilingual audits (`Pass 1`, `Pass 2`, `Stage 3.2 Post-Correction`) are AI-assisted linguistic/semantic checks against English `questions.jsonl` and `gold_answer` (which is stored identically in English across all 4 language variants). AI audits cannot substitute for native-speaker pragmatic fluency or clinician sign-off.
- **Ready for Research Benchmark Experiments:** The dataset (`200` records, `147 / 150` AI-approved multilingual + `50 / 50` human-reviewed English) is structurally valid (`validate_dataset.py` passes) and free of known translation/leakage defects for **research evaluation** (with `DOC-002` and `pending_human_validation` caveats disclosed).
- **Pending / Required Before Claiming Human Validation:**
  1. **Native-speaker human review** of `hi`, `te`, and `hinglish` records (prioritizing the `16` Stage 3.1/3.2 corrected records and the `12` `translation_re_review_required: true` records).
  2. **Clinical review** of `DRTB-008` (`DOC-001` p. 50 `<20 or <24 weeks` MTP wording) and remaining `13` `uncertain` English records (including `DOC-002` official-source verification).
  3. **Second independent reviewer** pass across all `200` records to achieve `independently_verified`.
