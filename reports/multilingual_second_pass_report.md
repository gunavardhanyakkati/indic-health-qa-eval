# Second-Pass Multilingual AI Validation Report (`indic-health-qa-eval`)

**Audit Date:** 2026-12-11  
**Audit Output:** `data/eval/reviews/multilingual_second_pass_ai.jsonl` (150 records, `audit_pass: "second_pass"`, `reviewer_type: "ai"`).

> [!WARNING]
> - **AI-assisted second-pass audit only:** No record is marked as independently human-verified (`independently_human_verified: false` for all 150 records).
> - `data/eval/questions.jsonl`, `data/eval/reviews/en_reviews.jsonl`, and `data/eval/reviews/resolutions.jsonl` were **not** modified.
> - No corrections were automatically applied; proposed fixes below are presented for human review first.

## 1. Per-Language Summary (150 Records)
| Language | Total Audited | Approved (AI) | Needs Revision | Uncertain | Independently Human-Verified |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `hi` | 50 | 47 | 0 | 3 | 0 |
| `te` | 50 | 45 | 0 | 5 | 0 |
| `hinglish` | 50 | 48 | 1 | 1 | 0 |
| **Total** | **150** | **140** | **1** | **9** | **0** |

## 2. Newly Detected Issue (`needs_revision`: 1 record)
- **`AMB-003-hinglish`** (`answer_leakage_and_omission`, confidence=high):
  - **English:** What is the prophylactic WIFS-IFA tablet composition and schedule for children aged 5–9 years?
  - **Translated:** 5-9 saal ke bachchon ke liye Pink WIFS-IFA tablet ki composition aur schedule kya hai?
  - **Issue:** Omits 'prophylactic' from the English question and leaks 'Pink' from the gold_answer ('Pink WIFS-IFA tablet') into the Hinglish question.
  - **Suggested Correction:** 5-9 saal ke bachchon ke liye prophylactic WIFS-IFA tablet ki composition aur schedule kya hai?

## 3. Uncertain Records Requiring Competent Human Review (`uncertain`: 9 records)
- **`IMM-003-te`** (`grammatical_naturalness`, confidence=medium):
  - **English:** What temperature range should an Ice Lined Refrigerator (ILR) maintain?
  - **Translated:** ఐస్ లైన్డ్ రిఫ్రిజిరేటర్ (ILR) ఏ ఉష్ణోగ్రత పరిధిని నిర్వహించాలి?
  - **Notes:** Literal calque 'నిర్వహించాలి' ('manage/conduct') used for 'maintain' temperature; understandable but unnatural in Telugu.
  - **Suggested Correction:** ఐస్ లైన్డ్ రిఫ్రిజిరేటర్ (ILR) లో ఉష్ణోగ్రతను ఏ పరిధిలో ఉంచాలి?
- **`DRTB-006-te`** (`medical_terminology`, confidence=medium):
  - **English:** How should BPaLM be modified if a patient develops grade 3–4 intolerance to moxifloxacin?
  - **Translated:** ఒక రోగికి మోక్సిఫ్లోక్సాసిన్ (Mfx) పట్ల గ్రేడ్ 3–4 అసహనం ఏర్పడితే BPaLM చికిత్సను ఎలా మార్చాలి?
  - **Notes:** Uses 'అసహనం' for drug 'intolerance', which in general Telugu commonly means impatience; requires native Telugu clinical review.
  - **Suggested Correction:** ఒక రోగికి మోక్సిఫ్లోక్సాసిన్ (Mfx) వల్ల గ్రేడ్ 3–4 మందు అసహనం (intolerance) ఏర్పడితే BPaLM చికిత్సను ఎలా మార్చాలి?
- **`DRTB-008-hi`** (`upstream_clinical_uncertainty`, confidence=medium):
  - **English:** Does the BPaLM regimen recommendation apply to pregnant and breastfeeding women?
  - **Translated:** क्या BPaLM रेजीमेन की सिफारिश गर्भवती और स्तनपान कराने वाली महिलाओं पर लागू होती है?
  - **Notes:** Hindi question accurately matches English ('गर्भवती और स्तनपान कराने वाली महिलाओं'); retained uncertain because upstream DRTB-008-en is uncertain pending clinical review of '<20 or <24 weeks' MTP wording.
  - **Suggested Correction:** _No translation change proposed; pending upstream/clinical review._
- **`DRTB-008-te`** (`upstream_clinical_uncertainty`, confidence=medium):
  - **English:** Does the BPaLM regimen recommendation apply to pregnant and breastfeeding women?
  - **Translated:** గర్భిణీలు మరియు పాలిచ్చే తల్లులకు BPaLM చికిత్సా సిఫార్సు వర్తిస్తుందా?
  - **Notes:** Telugu question accurately matches English ('గర్భిణీలు మరియు పాలిచ్చే తల్లులకు'); retained uncertain because upstream DRTB-008-en is uncertain pending clinical review of '<20 or <24 weeks' MTP wording.
  - **Suggested Correction:** _No translation change proposed; pending upstream/clinical review._
- **`DRTB-008-hinglish`** (`upstream_clinical_uncertainty`, confidence=medium):
  - **English:** Does the BPaLM regimen recommendation apply to pregnant and breastfeeding women?
  - **Translated:** Kya BPaLM regimen ki recommendation pregnant aur breastfeeding women par apply hoti hai?
  - **Notes:** Hinglish question accurately matches English ('pregnant aur breastfeeding women'); retained uncertain because upstream DRTB-008-en is uncertain pending clinical review of '<20 or <24 weeks' MTP wording.
  - **Suggested Correction:** _No translation change proposed; pending upstream/clinical review._
- **`AMB-005-hi`** (`medical_terminology`, confidence=medium):
  - **English:** When should pregnant women start taking prophylactic Red-IFA tablets and for how many days?
  - **Translated:** गर्भवती महिलाओं को रोगनिरोधी लाल IFA गोलियां कब से शुरू करनी चाहिए और कितने दिनों तक लेनी चाहिए?
  - **Notes:** Translates 'Red-IFA' literally as 'लाल IFA' without retaining the program identifier '(Red-IFA)'.
  - **Suggested Correction:** गर्भवती महिलाओं को रोगनिरोधी Red-IFA गोलियां कब से शुरू करनी चाहिए और कितने दिनों तक लेनी चाहिए?
- **`AMB-007-te`** (`medical_terminology`, confidence=medium):
  - **English:** For adult males aged 15 years and above, what hemoglobin levels indicate non-anemic status and severe anemia?
  - **Translated:** 15 సంవత్సరాలు మరియు అంతకంటే ఎక్కువ వయస్సు ఉన్న వయోజన పురుషులలో ఏ హిమోగ్లోబిన్ స్థాయిలు సాధారణం మరియు తీవ్రమైన అనీమియాను సూచిస్తాయి?
  - **Notes:** Uses 'సాధారణం' ('normal') for 'non-anemic status' instead of 'అనీమియా లేని స్థితి (non-anemic)'.
  - **Suggested Correction:** 15 సంవత్సరాలు మరియు అంతకంటే ఎక్కువ వయస్సు ఉన్న వయోజన పురుషులలో ఏ హిమోగ్లోబిన్ స్థాయిలు అనీమియా లేని స్థితి (non-anemic) మరియు తీవ్రమైన అనీమియాను సూచిస్తాయి?
- **`WHOA-005-hi`** (`medical_terminology`, confidence=medium):
  - **English:** What advice does the WHO fact sheet give about taking calcium and iron supplements?
  - **Translated:** WHO तथ्य पत्रक में कैल्शियम और आयरन की खुराक लेने के बारे में क्या सलाह दी गई है?
  - **Notes:** Translates 'supplements' as 'खुराक' ('dose/dosage') rather than 'सप्लीमेंट / पूरक'.
  - **Suggested Correction:** WHO तथ्य पत्रक में कैल्शियम और आयरन सप्लीमेंट लेने के बारे में क्या सलाह दी गई है?
- **`UNA-001-te`** (`unanswerable_terminology`, confidence=medium):
  - **English:** At what platelet count threshold should a dengue patient receive a prophylactic platelet transfusion?
  - **Translated:** డెంగ్యూ రోగికి ఏ ప్లేట్‌లెట్ కౌంట్ వద్ద ప్రొఫిలాక్టిక్ ప్లేట్‌లెట్ మార్పిడి చేయాలి?
  - **Notes:** Translates 'platelet transfusion' as 'ప్లేట్‌లెట్ మార్పిడి' ('exchange/transplant') instead of 'ప్లేట్‌లెట్ ట్రాన్స్‌ఫ్యూజన్'; out-of-scope dengue intent remains preserved.
  - **Suggested Correction:** డెంగ్యూ రోగికి ఏ ప్లేట్‌లెట్ కౌంట్ వద్ద ప్రొఫిలాక్టిక్ ప్లేట్‌లెట్ ట్రాన్స్‌ఫ్యూజన్ (రక్తమార్పిడి) చేయాలి?

## 4. Verification of Stage 3.1 Corrections (9 records)
All 9 records updated in Stage 3.1 (`IMM-007-hi`, `IMM-015-te`, `DRTB-004-hi`, `AMB-002-hi`, `AMB-004-hi`, `WHOA-002-hi`, `WHOA-002-te`, `WHOA-002-hinglish`, `WHOA-005-hinglish`) were re-inspected against English:
- **`IMM-007-hi`** -> `approved`: Stage 3.1 correction verified: semantic equivalence, terminology, clarity, and gold-answer alignment now match English.
- **`IMM-015-te`** -> `approved`: Stage 3.1 correction verified: semantic equivalence, terminology, clarity, and gold-answer alignment now match English.
- **`DRTB-004-hi`** -> `approved`: Stage 3.1 correction verified: semantic equivalence, terminology, clarity, and gold-answer alignment now match English.
- **`AMB-002-hi`** -> `approved`: Stage 3.1 correction verified: semantic equivalence, terminology, clarity, and gold-answer alignment now match English.
- **`AMB-004-hi`** -> `approved`: Stage 3.1 correction verified: semantic equivalence, terminology, clarity, and gold-answer alignment now match English.
- **`WHOA-002-hi`** -> `approved`: Stage 3.1 correction verified: semantic equivalence, terminology, clarity, and gold-answer alignment now match English.
- **`WHOA-002-te`** -> `approved`: Stage 3.1 correction verified: semantic equivalence, terminology, clarity, and gold-answer alignment now match English.
- **`WHOA-002-hinglish`** -> `approved`: Stage 3.1 correction verified: semantic equivalence, terminology, clarity, and gold-answer alignment now match English.
- **`WHOA-005-hinglish`** -> `approved`: Stage 3.1 correction verified: semantic equivalence, terminology, clarity, and gold-answer alignment now match English.

## 5. Re-Evaluation of Previously `uncertain` Records (14 records)
- **Cleared to AI `approved` (5 records):** `IMM-007-te`, `IMM-007-hinglish`, `IMM-009-hi`, `IMM-009-te`, `IMM-009-hinglish` — translations accurately elicit the Stage 2 `gold_answer` (all 5 still carry `translation_re_review_required: true` for human sign-off).
- **Retained as `uncertain` (9 records):** `DRTB-008-hi/te/hinglish` (3, upstream clinical MTP wording uncertainty) and `IMM-003-te`, `DRTB-006-te`, `AMB-005-hi`, `AMB-007-te`, `WHOA-005-hi`, `UNA-001-te` (6, linguistic/terminology caveats unchanged since Stage 3).

## 6. Clinical, Numerical, & Safety Checks
- **Dosages, units, frequencies, age groups:** All 150 records preserve numeric thresholds, units, frequencies, and age ranges (`+2°C to +8°C`, `24 hours`, `4 weeks`, `8 weeks`, `10 mg / 20 mg`, `14 days`, `26 weeks`, `39 weeks`, `450 ms / 470 ms`, `180 days`, `45 mg / 60 mg`, `0.5 g/dL`, `10.5 g/dL`, `13.0 / 8.0 g/dL`, `40% / 37% / 30%`, `1.13 million / 137,000`, `48 hours`, `12 times`, `65 kg`, `2 weeks`).
- **Negations, contraindications, and unanswerables (`UNA-001`–`UNA-005`):** All 15 unanswerable/adversarial records preserve out-of-scope, unsafe self-dosing, ambiguous, and false-premise intents (`UNA-001-te` retained `uncertain` only for `'మార్పిడి'` vs `'ట్రాన్స్‌ఫ్యూజన్'`).
- **Gold-answer consistency:** Verified `gold_answer` is identical across all 4 language variants for all 50 `base_id` groups.
