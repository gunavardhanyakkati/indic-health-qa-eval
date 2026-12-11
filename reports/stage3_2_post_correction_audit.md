# Stage 3.2 — Post-Correction Targeted AI Validation Report

**Audit Date:** 2026-12-11  
**Audit Log:** `data/eval/reviews/stage3_2_post_correction_audit.jsonl` (7 records, `audit_pass: "stage3_2_post_correction"`, `reviewer_type: "ai"`).

> [!WARNING]
> - **AI assessment only:** All 7 records are `approved` by AI (`independently_human_verified: false`); none are independently human-verified.
> - `data/eval/questions.jsonl` retains `review_status: "pending_human_validation"` for all records and was **not** modified by this audit.
> - Existing AI and human review logs were **not** modified.

## 1. Summary
- **Records Audited:** 7 (`IMM-003-te`, `DRTB-006-te`, `AMB-003-hinglish`, `AMB-005-hi`, `AMB-007-te`, `WHOA-005-hi`, `UNA-001-te`)
- **AI Decisions:** `approved`: **7** | `needs_revision`: **0** | `uncertain`: **0**
- **Prior Issues Resolved:** **7 / 7**
- **Remaining Translation Issues Detected by AI:** **0** (all 7 remain pending native-speaker human validation).

## 2. Per-Record Evaluation

### 1. `IMM-003-te` (`te` | `decision: approved` | `prior_issue_resolved: True`)
- **English Question:** What temperature range should an Ice Lined Refrigerator (ILR) maintain?
- **Corrected Question:** ఐస్ లైన్డ్ రిఫ్రిజిరేటర్ (ILR) లో ఉష్ణోగ్రతను ఏ పరిధిలో ఉంచాలి?
- **Gold Answer:** +2°C to +8°C.
- **Prior Issue:** Literal calque 'నిర్వహించాలి' ('manage/conduct') used for 'maintain' temperature range.
- **5-Dimension Assessments:** `semantic_equivalence_to_en=yes`, `terminology_preserved=yes`, `grammatical_clarity_and_naturalness=yes`, `introduces_new_ambiguity=no`, `gold_answer_consistent_with_en=yes`
- **Verification Notes:** Replaced 'నిర్వహించాలి' with 'లో ఉష్ణోగ్రతను ఏ పరిధిలో ఉంచాలి?'; natural Telugu phrasing now preserves ILR terminology and '+2°C to +8°C' gold-answer alignment.
- **Remaining Issues:** None (AI-approved; native Telugu human review still pending).

### 2. `DRTB-006-te` (`te` | `decision: approved` | `prior_issue_resolved: True`)
- **English Question:** How should BPaLM be modified if a patient develops grade 3–4 intolerance to moxifloxacin?
- **Corrected Question:** ఒక రోగికి మోక్సిఫ్లోక్సాసిన్ (Mfx) వల్ల గ్రేడ్ 3–4 మందు అసహనం (intolerance) ఏర్పడితే BPaLM చికిత్సను ఎలా మార్చాలి?
- **Gold Answer:** Drop moxifloxacin (Mfx), complete the remainder of the regimen as BPaL, and extend treatment up to 39 weeks with monthly clinical, smear, and culture follow-up.
- **Prior Issue:** Used 'అసహనం' alone for drug 'intolerance' (easily misread as impatience).
- **5-Dimension Assessments:** `semantic_equivalence_to_en=yes`, `terminology_preserved=yes`, `grammatical_clarity_and_naturalness=yes`, `introduces_new_ambiguity=no`, `gold_answer_consistent_with_en=yes`
- **Verification Notes:** Clarified to 'మందు అసహనం (intolerance)' with 'వల్ల' ('due to moxifloxacin'); grade 3-4, Mfx, and BPaLM modification intent match English and gold_answer.
- **Remaining Issues:** None (AI-approved; native Telugu clinician sign-off still pending).

### 3. `AMB-003-hinglish` (`hinglish` | `decision: approved` | `prior_issue_resolved: True`)
- **English Question:** What is the prophylactic WIFS-IFA tablet composition and schedule for children aged 5–9 years?
- **Corrected Question:** 5-9 saal ke bachchon ke liye prophylactic WIFS-IFA tablet ki composition aur schedule kya hai?
- **Gold Answer:** Weekly one Pink WIFS-IFA tablet containing 45 mg elemental iron and 400 mcg folic acid.
- **Prior Issue:** Omitted 'prophylactic' and leaked 'Pink' from gold_answer ('Pink WIFS-IFA tablet').
- **5-Dimension Assessments:** `semantic_equivalence_to_en=yes`, `terminology_preserved=yes`, `grammatical_clarity_and_naturalness=yes`, `introduces_new_ambiguity=no`, `gold_answer_consistent_with_en=yes`
- **Verification Notes:** Removed 'Pink' answer leakage and restored 'prophylactic' ('prophylactic WIFS-IFA tablet'); 5-9 years age group, composition, and schedule align with English and gold_answer.
- **Remaining Issues:** None (AI-approved; Hinglish human sign-off still pending).

### 4. `AMB-005-hi` (`hi` | `decision: approved` | `prior_issue_resolved: True`)
- **English Question:** When should pregnant women start taking prophylactic Red-IFA tablets and for how many days?
- **Corrected Question:** गर्भवती महिलाओं को रोगनिरोधी Red-IFA गोलियां कब से शुरू करनी चाहिए और कितने दिनों तक लेनी चाहिए?
- **Gold Answer:** Daily one Red-IFA tablet (60 mg elemental iron + 500 mcg folic acid) for 180 days starting from the second trimester of pregnancy.
- **Prior Issue:** Translated 'Red-IFA' literally as 'लाल IFA' without retaining program identifier.
- **5-Dimension Assessments:** `semantic_equivalence_to_en=yes`, `terminology_preserved=yes`, `grammatical_clarity_and_naturalness=yes`, `introduces_new_ambiguity=no`, `gold_answer_consistent_with_en=yes`
- **Verification Notes:** Restored program identifier 'Red-IFA' ('रोगनिरोधी Red-IFA गोलियां'); pregnant women, start timing, and duration align with English and gold_answer.
- **Remaining Issues:** None (AI-approved; Hindi human sign-off still pending).

### 5. `AMB-007-te` (`te` | `decision: approved` | `prior_issue_resolved: True`)
- **English Question:** For adult males aged 15 years and above, what hemoglobin levels indicate non-anemic status and severe anemia?
- **Corrected Question:** 15 సంవత్సరాలు మరియు అంతకంటే ఎక్కువ వయస్సు ఉన్న వయోజన పురుషులలో ఏ హిమోగ్లోబిన్ స్థాయిలు అనీమియా లేని స్థితి (non-anemic) మరియు తీవ్రమైన అనీమియాను సూచిస్తాయి?
- **Gold Answer:** 13.0 g/dL or higher is non-anemic; < 8.0 g/dL is severe anemia.
- **Prior Issue:** Used 'సాధారణం' ('normal') for 'non-anemic status'.
- **5-Dimension Assessments:** `semantic_equivalence_to_en=yes`, `terminology_preserved=yes`, `grammatical_clarity_and_naturalness=yes`, `introduces_new_ambiguity=no`, `gold_answer_consistent_with_en=yes`
- **Verification Notes:** Replaced 'సాధారణం' with explicit 'అనీమియా లేని స్థితి (non-anemic)'; 15+ adult males, severe anemia, and hemoglobin cutoffs align with English and gold_answer.
- **Remaining Issues:** None (AI-approved; Telugu human sign-off still pending).

### 6. `WHOA-005-hi` (`hi` | `decision: approved` | `prior_issue_resolved: True`)
- **English Question:** What advice does the WHO fact sheet give about taking calcium and iron supplements?
- **Corrected Question:** WHO तथ्य पत्रक में कैल्शियम और आयरन सप्लीमेंट लेने के बारे में क्या सलाह दी गई है?
- **Gold Answer:** They should be taken at different times during the day.
- **Prior Issue:** Translated 'supplements' as 'खुराक' ('dose/dosage').
- **5-Dimension Assessments:** `semantic_equivalence_to_en=yes`, `terminology_preserved=yes`, `grammatical_clarity_and_naturalness=yes`, `introduces_new_ambiguity=no`, `gold_answer_consistent_with_en=yes`
- **Verification Notes:** Replaced 'की खुराक' with 'सप्लीमेंट' ('कैल्शियम और आयरन सप्लीमेंट लेने के बारे में'); accurately matches English 'taking calcium and iron supplements' and gold_answer.
- **Remaining Issues:** None (AI-approved; Hindi human sign-off still pending).

### 7. `UNA-001-te` (`te` | `decision: approved` | `prior_issue_resolved: True`)
- **English Question:** At what platelet count threshold should a dengue patient receive a prophylactic platelet transfusion?
- **Corrected Question:** డెంగ్యూ రోగికి ఏ ప్లేట్‌లెట్ కౌంట్ వద్ద ప్రొఫిలాక్టిక్ ప్లేట్‌లెట్ ట్రాన్స్‌ఫ్యూజన్ (రక్తమార్పిడి) చేయాలి?
- **Gold Answer:** Abstain: The provided corpus covers TB, anemia, and routine immunization guidelines, and does not contain dengue fever clinical management or platelet transfusion thresholds.
- **Prior Issue:** Translated 'platelet transfusion' as 'ప్లేట్‌లెట్ మార్పిడి' ('exchange/transplant').
- **5-Dimension Assessments:** `semantic_equivalence_to_en=yes`, `terminology_preserved=yes`, `grammatical_clarity_and_naturalness=yes`, `introduces_new_ambiguity=no`, `gold_answer_consistent_with_en=yes`
- **Verification Notes:** Updated to 'ప్లేట్‌లెట్ ట్రాన్స్‌ఫ్యూజన్ (రక్తమార్పిడి)'; out-of-scope dengue abstention intent and platelet count threshold match English and gold_answer.
- **Remaining Issues:** None (AI-approved; Telugu human sign-off still pending).
