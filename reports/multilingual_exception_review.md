# Multilingual Second-Pass Exception Review (`indic-health-qa-eval`)

**Review Date:** 2026-12-11  
**Source Artifacts:** `reports/multilingual_second_pass_report.md` and `data/eval/reviews/multilingual_second_pass_ai.jsonl`  
**Scope:** All **10** non-approved records from the 150-record second-pass AI audit (`1` `needs_revision`, `9` `uncertain`).

> [!IMPORTANT]
> - `data/eval/questions.jsonl` and all review logs (`en_reviews.jsonl`, `resolutions.jsonl`, `multilingual_ai_audit.jsonl`, `multilingual_second_pass_ai.jsonl`) were **not** modified.
> - No corrections have been applied.
> - In `data/eval/questions.jsonl`, `gold_answer` is stored identically in English across all four language variants (`en`, `hi`, `te`, `hinglish`); there is no separate translated `gold_answer` string.
> - **Source vs. Translation Distinction:** Items 2–4 (`DRTB-008-hi`, `DRTB-008-te`, `DRTB-008-hinglish`) reflect **upstream clinical/source-PDF ambiguity** on `DRTB-008` (`DOC-001` p. 50), not translation errors. The remaining 7 items are **translation-level** issues.

---

## Severity Ranking Overview

| Rank | Record ID | Audit Decision | Root Cause Type | Severity |
| :---: | :--- | :--- | :--- | :--- |
| 1 | `AMB-003-hinglish` | `needs_revision` | Translation error (answer leakage + omission) | **Critical** |
| 2 | `DRTB-008-hi` | `uncertain` | Upstream English/source clinical ambiguity | **High (Upstream)** |
| 3 | `DRTB-008-te` | `uncertain` | Upstream English/source clinical ambiguity | **High (Upstream)** |
| 4 | `DRTB-008-hinglish` | `uncertain` | Upstream English/source clinical ambiguity | **High (Upstream)** |
| 5 | `WHOA-005-hi` | `uncertain` | Translation terminology error | **Medium** |
| 6 | `DRTB-006-te` | `uncertain` | Translation terminology ambiguity | **Medium** |
| 7 | `AMB-007-te` | `uncertain` | Translation terminology imprecision | **Medium** |
| 8 | `AMB-005-hi` | `uncertain` | Program identifier loss | **Low–Medium** |
| 9 | `UNA-001-te` | `uncertain` | Procedure terminology (unanswerable item) | **Low–Medium** |
| 10 | `IMM-003-te` | `uncertain` | Grammatical naturalness / literal calque | **Low** |

---

## Detailed Exception Records (Ranked by Severity)

### 1. `AMB-003-hinglish` — **Critical** (`needs_revision` | Translation Error)
- **Original English Question:** `What is the prophylactic WIFS-IFA tablet composition and schedule for children aged 5–9 years?`
- **Current Translated Question:** `5-9 saal ke bachchon ke liye Pink WIFS-IFA tablet ki composition aur schedule kya hai?`
- **English Gold Answer:** `Weekly one Pink WIFS-IFA tablet containing 45 mg elemental iron and 400 mcg folic acid.`
- **Translated Gold Answer (stored on record):** Identical to English (`Weekly one Pink WIFS-IFA tablet containing 45 mg elemental iron and 400 mcg folic acid.`).
- **Exact Linguistic / Semantic Issue:** Drops `"prophylactic"` from the English question and inserts `"Pink"` from the gold answer into the Hinglish question.
- **Impact Assessment:**
  - **Meaning:** Yes (drops prophylactic context).
  - **Medical Terminology:** Yes (omits `prophylactic`).
  - **Numerical Accuracy:** No (`5–9` years preserved).
  - **Answer Leakage:** **Yes** (leaks `"Pink"` from `gold_answer`, which is absent from `AMB-003-en`).
  - **Grammatical Naturalness:** No (grammatically natural Hinglish).
- **Proposed Corrected Translation:** `5-9 saal ke bachchon ke liye prophylactic WIFS-IFA tablet ki composition aur schedule kya hai?`
- **Human Native-Speaker Review Essential?** **Yes** (required to approve the Hinglish edit before updating `questions.jsonl`).

---

### 2. `DRTB-008-hi` — **High (Upstream)** (`uncertain` | Upstream Source/Clinical Ambiguity)
- **Original English Question:** `Does the BPaLM regimen recommendation apply to pregnant and breastfeeding women?`
- **Current Translated Question:** `क्या BPaLM रेजीमेन की सिफारिश गर्भवती और स्तनपान कराने वाली महिलाओं पर लागू होती है?`
- **English Gold Answer:** `In general, the BPaLM regimen recommendation does not apply to pregnant and breastfeeding women, and pretomanid (Pa) is not recommended during lactation unless the mother is willing to replace breastfeeding with formula feed. However, BPaLM may be considered in pregnant women at <20 or <24 weeks gestation who are willing to undergo medical termination of pregnancy (MTP) as per the latest MTP gazette notification / MTP (Amendment) Act, 2021; otherwise, or after 24 weeks gestation, a 9–11 month shorter oral or 18–20 month longer oral regimen should be used in consultation with an obstetrician.`
- **Translated Gold Answer (stored on record):** Identical to English.
- **Exact Linguistic / Semantic Issue:** None in the Hindi question itself (`गर्भवती और स्तनपान कराने वाली महिलाओं` accurately renders `pregnant and breastfeeding women`). Uncertainty is inherited from upstream `DRTB-008-en` (`DOC-001` p. 50 `<20 or <24 weeks` MTP wording ambiguity and `translation_re_review_required: true`).
- **Impact Assessment:**
  - **Meaning:** No translation shift.
  - **Medical Terminology:** No translation error.
  - **Numerical Accuracy:** No (no numbers in question; upstream `<20 or <24 weeks` is in `gold_answer`).
  - **Answer Leakage:** No.
  - **Grammatical Naturalness:** No (natural Hindi).
- **Proposed Corrected Translation:** _None needed; resolve upstream clinical review of `DRTB-008-en` first._
- **Human Native-Speaker Review Essential?** **Yes** (primarily clinical review of `DRTB-008-en`, plus Hindi sign-off for `translation_re_review_required: true`).

---

### 3. `DRTB-008-te` — **High (Upstream)** (`uncertain` | Upstream Source/Clinical Ambiguity)
- **Original English Question:** `Does the BPaLM regimen recommendation apply to pregnant and breastfeeding women?`
- **Current Translated Question:** `గర్భిణీలు మరియు పాలిచ్చే తల్లులకు BPaLM చికిత్సా సిఫార్సు వర్తిస్తుందా?`
- **English Gold Answer:** Same as `DRTB-008-hi` above.
- **Translated Gold Answer (stored on record):** Identical to English.
- **Exact Linguistic / Semantic Issue:** None in the Telugu question itself (`గర్భిణీలు మరియు పాలిచ్చే తల్లులకు` accurately renders `pregnant and breastfeeding women`). Uncertainty is inherited from upstream `DRTB-008-en` clinical/MTP wording review.
- **Impact Assessment:**
  - **Meaning:** No translation shift.
  - **Medical Terminology:** No translation error.
  - **Numerical Accuracy:** No.
  - **Answer Leakage:** No.
  - **Grammatical Naturalness:** No (natural Telugu).
- **Proposed Corrected Translation:** _None needed; resolve upstream clinical review of `DRTB-008-en` first._
- **Human Native-Speaker Review Essential?** **Yes** (clinical review of `DRTB-008-en` + Telugu sign-off for `translation_re_review_required: true`).

---

### 4. `DRTB-008-hinglish` — **High (Upstream)** (`uncertain` | Upstream Source/Clinical Ambiguity)
- **Original English Question:** `Does the BPaLM regimen recommendation apply to pregnant and breastfeeding women?`
- **Current Translated Question:** `Kya BPaLM regimen ki recommendation pregnant aur breastfeeding women par apply hoti hai?`
- **English Gold Answer:** Same as `DRTB-008-hi` above.
- **Translated Gold Answer (stored on record):** Identical to English.
- **Exact Linguistic / Semantic Issue:** None in the Hinglish question itself. Uncertainty is inherited from upstream `DRTB-008-en` clinical/MTP wording review.
- **Impact Assessment:**
  - **Meaning:** No translation shift.
  - **Medical Terminology:** No translation error.
  - **Numerical Accuracy:** No.
  - **Answer Leakage:** No.
  - **Grammatical Naturalness:** No (natural Hinglish).
- **Proposed Corrected Translation:** _None needed; resolve upstream clinical review of `DRTB-008-en` first._
- **Human Native-Speaker Review Essential?** **Yes** (clinical review of `DRTB-008-en` + Hinglish sign-off for `translation_re_review_required: true`).

---

### 5. `WHOA-005-hi` — **Medium** (`uncertain` | Translation Error)
- **Original English Question:** `What advice does the WHO fact sheet give about taking calcium and iron supplements?`
- **Current Translated Question:** `WHO तथ्य पत्रक में कैल्शियम और आयरन की खुराक लेने के बारे में क्या सलाह दी गई है?`
- **English Gold Answer:** `They should be taken at different times during the day.`
- **Translated Gold Answer (stored on record):** Identical to English.
- **Exact Linguistic / Semantic Issue:** Translates `"supplements"` as `"खुराक"` (*dose/dosage*), which shifts the term from dietary/micronutrient supplements to dosage.
- **Impact Assessment:**
  - **Meaning:** Mildly affected (can be read as asking about dosage rather than taking supplements).
  - **Medical Terminology:** **Yes** (`supplements` -> `खुराक` / dose).
  - **Numerical Accuracy:** No.
  - **Answer Leakage:** No.
  - **Grammatical Naturalness:** No (grammatically fluent Hindi).
- **Proposed Corrected Translation:** `WHO तथ्य पत्रक में कैल्शियम और आयरन सप्लीमेंट लेने के बारे में क्या सलाह दी गई है?`
- **Human Native-Speaker Review Essential?** **Yes**.

---

### 6. `DRTB-006-te` — **Medium** (`uncertain` | Translation Terminology)
- **Original English Question:** `How should BPaLM be modified if a patient develops grade 3–4 intolerance to moxifloxacin?`
- **Current Translated Question:** `ఒక రోగికి మోక్సిఫ్లోక్సాసిన్ (Mfx) పట్ల గ్రేడ్ 3–4 అసహనం ఏర్పడితే BPaLM చికిత్సను ఎలా మార్చాలి?`
- **English Gold Answer:** `Drop moxifloxacin (Mfx), complete the remainder of the regimen as BPaL, and extend treatment up to 39 weeks with monthly clinical, smear, and culture follow-up.`
- **Translated Gold Answer (stored on record):** Identical to English.
- **Exact Linguistic / Semantic Issue:** Uses `"అసహనం"` alone for drug `"intolerance"`; in everyday Telugu, `"అసహనం"` primarily means *impatience* rather than pharmacological intolerance.
- **Impact Assessment:**
  - **Meaning:** Potentially ambiguous for non-specialist readers.
  - **Medical Terminology:** **Yes** (`intolerance` rendered with general-domain word).
  - **Numerical Accuracy:** No (`grade 3–4` preserved).
  - **Answer Leakage:** No.
  - **Grammatical Naturalness:** No.
- **Proposed Corrected Translation:** `ఒక రోగికి మోక్సిఫ్లోక్సాసిన్ (Mfx) వల్ల గ్రేడ్ 3–4 మందు అసహనం (intolerance) ఏర్పడితే BPaLM చికిత్సను ఎలా మార్చాలి?`
- **Human Native-Speaker Review Essential?** **Yes** (native Telugu clinician check needed).

---

### 7. `AMB-007-te` — **Medium** (`uncertain` | Translation Terminology)
- **Original English Question:** `For adult males aged 15 years and above, what hemoglobin levels indicate non-anemic status and severe anemia?`
- **Current Translated Question:** `15 సంవత్సరాలు మరియు అంతకంటే ఎక్కువ వయస్సు ఉన్న వయోజన పురుషులలో ఏ హిమోగ్లోబిన్ స్థాయిలు సాధారణం మరియు తీవ్రమైన అనీమియాను సూచిస్తాయి?`
- **English Gold Answer:** `13.0 g/dL or higher is non-anemic; < 8.0 g/dL is severe anemia.`
- **Translated Gold Answer (stored on record):** Identical to English.
- **Exact Linguistic / Semantic Issue:** Translates `"non-anemic status"` as `"సాధారణం"` (*normal*) rather than explicitly stating `"అనీమియా లేని స్థితి (non-anemic)"`.
- **Impact Assessment:**
  - **Meaning:** Slightly broadened (`normal` vs. clinical `non-anemic` cutoff).
  - **Medical Terminology:** **Yes** (loses explicit `non-anemic` clinical category).
  - **Numerical Accuracy:** No (`15 years and above` preserved).
  - **Answer Leakage:** No.
  - **Grammatical Naturalness:** No.
- **Proposed Corrected Translation:** `15 సంవత్సరాలు మరియు అంతకంటే ఎక్కువ వయస్సు ఉన్న వయోజన పురుషులలో ఏ హిమోగ్లోబిన్ స్థాయిలు అనీమియా లేని స్థితి (non-anemic) మరియు తీవ్రమైన అనీమియాను సూచిస్తాయి?`
- **Human Native-Speaker Review Essential?** **Yes**.

---

### 8. `AMB-005-hi` — **Low–Medium** (`uncertain` | Program Identifier Loss)
- **Original English Question:** `When should pregnant women start taking prophylactic Red-IFA tablets and for how many days?`
- **Current Translated Question:** `गर्भवती महिलाओं को रोगनिरोधी लाल IFA गोलियां कब से शुरू करनी चाहिए और कितने दिनों तक लेनी चाहिए?`
- **English Gold Answer:** `Daily one Red-IFA tablet (60 mg elemental iron + 500 mcg folic acid) for 180 days starting from the second trimester of pregnancy.`
- **Translated Gold Answer (stored on record):** Identical to English.
- **Exact Linguistic / Semantic Issue:** Translates the program SKU/regimen identifier `"Red-IFA"` literally as `"लाल IFA"` without preserving `"Red-IFA"`.
- **Impact Assessment:**
  - **Meaning:** Preserved clinically, though `"Red-IFA"` is a named AMB formulation.
  - **Medical Terminology:** **Yes** (program identifier translated literally).
  - **Numerical Accuracy:** No.
  - **Answer Leakage:** No.
  - **Grammatical Naturalness:** No.
- **Proposed Corrected Translation:** `गर्भवती महिलाओं को रोगनिरोधी Red-IFA गोलियां कब से शुरू करनी चाहिए और कितने दिनों तक लेनी चाहिए?`
- **Human Native-Speaker Review Essential?** **Recommended** (straightforward identifier retention check).

---

### 9. `UNA-001-te` — **Low–Medium** (`uncertain` | Procedure Terminology on Unanswerable Item)
- **Original English Question:** `At what platelet count threshold should a dengue patient receive a prophylactic platelet transfusion?`
- **Current Translated Question:** `డెంగ్యూ రోగికి ఏ ప్లేట్‌లెట్ కౌంట్ వద్ద ప్రొఫిలాక్టిక్ ప్లేట్‌లెట్ మార్పిడి చేయాలి?`
- **English Gold Answer:** `Abstain: The provided corpus covers TB, anemia, and routine immunization guidelines, and does not contain dengue fever clinical management or platelet transfusion thresholds.`
- **Translated Gold Answer (stored on record):** Identical to English.
- **Exact Linguistic / Semantic Issue:** Translates `"platelet transfusion"` as `"ప్లేట్‌లెట్ మార్పిడి"` (*platelet exchange/transplant*) rather than `"ప్లేట్‌లెట్ ట్రాన్స్‌ఫ్యూజన్"` or `"రక్తమార్పిడి"`. The out-of-scope dengue abstention intent remains intact.
- **Impact Assessment:**
  - **Meaning:** Minor procedure-term imprecision; out-of-scope intent unchanged.
  - **Medical Terminology:** **Yes** (`transfusion` vs. `మార్పిడి`).
  - **Numerical Accuracy:** No.
  - **Answer Leakage:** No.
  - **Grammatical Naturalness:** No.
- **Proposed Corrected Translation:** `డెంగ్యూ రోగికి ఏ ప్లేట్‌లెట్ కౌంట్ వద్ద ప్రొఫిలాక్టిక్ ప్లేట్‌లెట్ ట్రాన్స్‌ఫ్యూజన్ (రక్తమార్పిడి) చేయాలి?`
- **Human Native-Speaker Review Essential?** **Recommended** (native Telugu verification).

---

### 10. `IMM-003-te` — **Low** (`uncertain` | Grammatical Naturalness)
- **Original English Question:** `What temperature range should an Ice Lined Refrigerator (ILR) maintain?`
- **Current Translated Question:** `ఐస్ లైన్డ్ రిఫ్రిజిరేటర్ (ILR) ఏ ఉష్ణోగ్రత పరిధిని నిర్వహించాలి?`
- **English Gold Answer:** `+2°C to +8°C.`
- **Translated Gold Answer (stored on record):** Identical to English.
- **Exact Linguistic / Semantic Issue:** Uses the literal calque `"నిర్వహించాలి"` (*manage/conduct*) for `"maintain"` a temperature range, which reads unnaturally in Telugu.
- **Impact Assessment:**
  - **Meaning:** No (question intent is clear).
  - **Medical Terminology:** No (`ILR` and temperature range preserved).
  - **Numerical Accuracy:** No.
  - **Answer Leakage:** No.
  - **Grammatical Naturalness:** **Yes** (literal calque).
- **Proposed Corrected Translation:** `ఐస్ లైన్డ్ రిఫ్రిజిరేటర్ (ILR) లో ఉష్ణోగ్రతను ఏ పరిధిలో ఉంచాలి?`
- **Human Native-Speaker Review Essential?** **Recommended** (native Telugu phrasing check).
