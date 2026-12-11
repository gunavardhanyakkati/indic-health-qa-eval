# Multilingual AI Validation Report — Stage 3 (`indic-health-qa-eval`)

**Audit Date:** 2026-12-11  
**Audit Output:** `data/eval/reviews/multilingual_ai_audit.jsonl` (150 records, `reviewer_type: "ai"`).

> [!WARNING]
> - **AI-assisted audit only:** No AI-reviewed record is marked as independently human-verified.
> - `data/eval/questions.jsonl` and `data/eval/reviews/en_reviews.jsonl` were **not** modified.
> - English human review (`en_reviews.jsonl`) covers **48 / 50** base questions (`IMM-003` and `IMM-004` are absent from `en_reviews.jsonl`; 32 `approved`, 16 `uncertain`).

## 1. Per-Language Summary (150 Records)
| Language | Total Reviewed | Approved (AI) | Needs Revision | Uncertain |
| :--- | :---: | :---: | :---: | :---: |
| `hi` | 50 | 41 | 5 | 4 |
| `te` | 50 | 41 | 2 | 7 |
| `hinglish` | 50 | 45 | 2 | 3 |
| **Total** | **150** | **127** | **9** | **14** |

## 2. Issues Grouped by Language & Category
| Language | Category | Count |
| :--- | :--- | :---: |
| `hi` | `medical_terminology` | 6 |
| `hi` | `semantic_drift_stage2` | 1 |
| `hi` | `stage2_gold_update` | 2 |
| `hinglish` | `intent_shift` | 1 |
| `hinglish` | `semantic_drift_stage2` | 1 |
| `hinglish` | `stage2_gold_update` | 3 |
| `te` | `grammatical_naturalness` | 1 |
| `te` | `medical_terminology` | 3 |
| `te` | `semantic_drift_stage2` | 1 |
| `te` | `stage2_gold_update` | 3 |
| `te` | `unanswerable_terminology` | 1 |

## 3. Records Requiring Revision (`needs_revision`: 9 records)
- **`IMM-007-hi`** (`medical_terminology`, confidence=high):
  - **Issue:** Translates 'Complete Immunization' as 'पूर्ण टीकाकरण', colliding with IMM-006-hi which used 'पूर्ण टीकाकरण' for 'Full Immunization' (1 yr vs 2 yr UIP definitions). Also flagged for Stage 2 gold_answer update.
  - **Original:** उम्र के संदर्भ में 'पूर्ण टीकाकरण' (Complete Immunization) 'FIC प्लस' से किस प्रकार भिन्न है?
  - **Proposed:** उम्र के संदर्भ में 'कंप्लीट इम्यूनाइजेशन' (Complete Immunization) 'FIC प्लस' से किस प्रकार भिन्न है?
- **`IMM-015-te`** (`medical_terminology`, confidence=high):
  - **Issue:** Uses 'శిశువుకు' (infant) for a 1–5 year old child and translates 'omitted' as 'ఇవ్వకూడదు' (must not be given / contraindicated) rather than 'ఇవ్వాల్సిన అవసరం లేదు / వదిలివేయబడతాయి' (omitted/not needed).
  - **Original:** 1 నుండి 5 సంవత్సరాల మధ్య వయస్సు గల టీకాలు వేయని శిశువుకు ఏ టీకాలు ఇవ్వాలి మరియు ఏ టీకాలు ఇవ్వకూడదు?
  - **Proposed:** 1 నుండి 5 సంవత్సరాల మధ్య వయస్సు గల టీకాలు వేయని పిల్లలకు ఏ టీకాలు ఇవ్వాలి మరియు ఏ టీకాలను వదిలివేయాలి?
- **`DRTB-004-hi`** (`medical_terminology`, confidence=high):
  - **Issue:** Translates 'contraindications' as 'मतभेद' (difference of opinion/disagreement), which is incorrect in medical Hindi.
  - **Original:** BPaLM रेजीमेन के लिए मुख्य बहिष्करण मानदंड (exclusion criteria) और मतभेद (contraindications) क्या हैं?
  - **Proposed:** BPaLM रेजीमेन के लिए मुख्य बहिष्करण मानदंड (exclusion criteria) और निषेध (contraindications) क्या हैं?
- **`AMB-002-hi`** (`medical_terminology`, confidence=high):
  - **Issue:** Translates 'regimen' as 'नियम' (rule) and omits 'syrup' (even though gold_answer specifies 1 ml IFA syrup for 6–59 months).
  - **Original:** 6–59 महीने के बच्चों के लिए रोगनिरोधी (prophylactic) IFA की खुराक और नियम क्या है?
  - **Proposed:** 6–59 महीने के बच्चों के लिए रोगनिरोधी (prophylactic) IFA सिरप की खुराक और उपचार-पद्धति (regimen) क्या है?
- **`AMB-004-hi`** (`medical_terminology`, confidence=high):
  - **Issue:** Translates 'regimen' as 'नियम' (rule) instead of 'उपचार-पद्धति / खुराक व्यवस्था (regimen)'.
  - **Original:** 10–19 वर्ष के किशोरों के लिए किस रोगनिरोधी IFA नियम की सिफारिश की गई है?
  - **Proposed:** 10–19 वर्ष के किशोरों के लिए किस रोगनिरोधी IFA खुराक व्यवस्था (regimen) की सिफारिश की गई है?
- **`WHOA-002-hi`** (`semantic_drift_stage2`, confidence=high):
  - **Issue:** Stage 2 updated WHOA-002-en and gold_answer to cover both common/non-specific and severe anaemia symptoms; Hindi still asks only for 'सामान्य लक्षण' (common symptoms).
  - **Original:** WHO तथ्य पत्रक में एनीमिया के कौन से सामान्य लक्षण और संकेत सूचीबद्ध हैं?
  - **Proposed:** WHO तथ्य पत्रक में एनीमिया के कौन से लक्षण और संकेत (सामान्य/गैर-विशिष्ट लक्षण और गंभीर एनीमिया के लक्षण सहित) सूचीबद्ध हैं?
- **`WHOA-002-te`** (`semantic_drift_stage2`, confidence=high):
  - **Issue:** Stage 2 updated WHOA-002-en and gold_answer to cover both common/non-specific and severe anaemia symptoms; Telugu still asks only for 'సాధారణ లక్షణాలు' (common symptoms).
  - **Original:** WHO ఫ్యాక్ట్ షీట్‌లో అనీమియా యొక్క సాధారణ లక్షణాలు మరియు సంకేతాలు ఏమిటి?
  - **Proposed:** WHO ఫ్యాక్ట్ షీట్‌లో అనీమియా యొక్క ఏ లక్షణాలు మరియు సంకేతాలు (సాధారణ/నాన్-స్పెసిఫిక్ లక్షణాలు మరియు తీవ్రమైన అనీమియా లక్షణాలతో సహా) జాబితా చేయబడ్డాయి?
- **`WHOA-002-hinglish`** (`semantic_drift_stage2`, confidence=high):
  - **Issue:** Stage 2 updated WHOA-002-en and gold_answer to distinguish common/non-specific and severe anaemia symptoms; Hinglish still asks only for 'common signs aur symptoms'.
  - **Original:** WHO fact sheet mein anaemia ke kaun se common signs aur symptoms bataye gaye hain?
  - **Proposed:** WHO fact sheet mein anaemia ke kaun se signs aur symptoms (common/non-specific symptoms aur severe anaemia symptoms sahit) bataye gaye hain?
- **`WHOA-005-hinglish`** (`intent_shift`, confidence=high):
  - **Issue:** Inserts 'ek saath' ('taking together'), which is absent from the English question ('about taking calcium and iron supplements') and introduces a leading assumption.
  - **Original:** Calcium aur iron supplements ek saath lene ke baare mein WHO fact sheet kya advice deta hai?
  - **Proposed:** Calcium aur iron supplements lene ke baare mein WHO fact sheet kya advice deta hai?

## 4. Uncertain Records Requiring Competent Human Review (`uncertain`: 14 records)
- **`IMM-003-te`** (`grammatical_naturalness`, confidence=medium): Literal calque 'నిర్వహించాలి' ('manage/conduct') used for 'maintain' temperature; understandable but slightly unnatural in Telugu. | **Suggested:** ఐస్ లైన్డ్ రిఫ్రిజిరేటర్ (ILR) లో ఉష్ణోగ్రతను ఏ పరిధిలో ఉంచాలి?
- **`IMM-007-te`** (`stage2_gold_update`, confidence=medium): Question translation preserves 'కంప్లీట్ ఇమ్యునైజేషన్' vs 'FIC ప్లస్', but Stage 2 updated the English gold_answer; requires competent Telugu reviewer check.
- **`IMM-007-hinglish`** (`stage2_gold_update`, confidence=medium): Hinglish phrasing preserves both UIP terms accurately; flagged uncertain due to Stage 2 gold_answer update.
- **`IMM-009-hi`** (`stage2_gold_update`, confidence=medium): Hindi question accurately asks within how many hours of birth; flagged uncertain due to Stage 2 gold_answer refinement.
- **`IMM-009-te`** (`stage2_gold_update`, confidence=medium): Telugu question accurately asks within how many hours of birth; flagged uncertain due to Stage 2 gold_answer refinement.
- **`IMM-009-hinglish`** (`stage2_gold_update`, confidence=medium): Hinglish question accurately preserves 24-hour birth dose intent; flagged uncertain due to Stage 2 gold_answer refinement.
- **`DRTB-006-te`** (`medical_terminology`, confidence=medium): Uses 'అసహనం' for drug 'intolerance', which in general Telugu often means impatience; native Telugu clinician review recommended. | **Suggested:** ఒక రోగికి మోక్సిఫ్లోక్సాసిన్ (Mfx) వల్ల గ్రేడ్ 3–4 మందు అసహనం (intolerance) ఏర్పడితే BPaLM చికిత్సను ఎలా మార్చాలి?
- **`DRTB-008-hi`** (`stage2_gold_update`, confidence=medium): Hindi question matches English question; flagged uncertain because Stage 2 updated gold_answer and English human review marked DRTB-008 uncertain for clinical MTP wording.
- **`DRTB-008-te`** (`stage2_gold_update`, confidence=medium): Telugu question matches English question; flagged uncertain due to Stage 2 gold_answer refinement and pending clinical review.
- **`DRTB-008-hinglish`** (`stage2_gold_update`, confidence=medium): Hinglish question matches English question; flagged uncertain due to Stage 2 gold_answer refinement and pending clinical review.
- **`AMB-005-hi`** (`medical_terminology`, confidence=medium): Translates 'Red-IFA' literally as 'लाल IFA' without retaining the program identifier '(Red-IFA)'. | **Suggested:** गर्भवती महिलाओं को रोगनिरोधी Red-IFA गोलियां कब से शुरू करनी चाहिए और कितने दिनों तक लेनी चाहिए?
- **`AMB-007-te`** (`medical_terminology`, confidence=medium): Uses 'సాధారణం' ('normal') for 'non-anemic status' instead of 'అనీమియా లేని స్థితి (non-anemic)'. | **Suggested:** 15 సంవత్సరాలు మరియు అంతకంటే ఎక్కువ వయస్సు ఉన్న వయోజన పురుషులలో ఏ హిమోగ్లోబిన్ స్థాయిలు అనీమియా లేని స్థితి (non-anemic) మరియు తీవ్రమైన అనీమియాను సూచిస్తాయి?
- **`WHOA-005-hi`** (`medical_terminology`, confidence=medium): Translates 'supplements' as 'खुराक' ('dose/dosage') rather than 'सप्लीमेंट / पूरक'. | **Suggested:** WHO तथ्य पत्रक में कैल्शियम और आयरन सप्लीमेंट लेने के बारे में क्या सलाह दी गई है?
- **`UNA-001-te`** (`unanswerable_terminology`, confidence=medium): Translates 'platelet transfusion' as 'ప్లేట్‌లెట్ మార్పిడి' ('exchange/transplant') rather than 'ప్లేట్‌లెట్ ట్రాన్స్‌ఫ్యూజన్ / రక్తమార్పిడి'; out-of-scope dengue intent is still preserved. | **Suggested:** డెంగ్యూ రోగికి ఏ ప్లేట్‌లెట్ కౌంట్ వద్ద ప్రొఫిలాక్టిక్ ప్లేట్‌లెట్ ట్రాన్స్‌ఫ్యూజన్ (మార్పిడి) చేయాలి?

## 5. Specific Audit Checks
- **Medical terminology issues:** `IMM-007-hi` (collides `'पूर्ण टीकाकरण'` for Complete vs Full Immunization), `DRTB-004-hi` (`'मतभेद'` used for contraindications), `AMB-002-hi` & `AMB-004-hi` (`'नियम'` used for regimen; `AMB-002-hi` omits syrup), `IMM-015-te` (`'శిశువుకు'` infant for 1–5 yr child and `'ఇవ్వకూడదు'` for omitted), `DRTB-006-te` (`'అసహనం'`), `AMB-005-hi` (`'लाल IFA'` drops identifier), `AMB-007-te` (`'సాధారణం'` for non-anemic), `WHOA-005-hi` (`'खुराक'` for supplements).
- **Numerical, dosage, and unit preservation:** All 150 records preserve numeric values, percentages, age ranges, and units (`+2°C to +8°C`, `24 hours`, `4 weeks`, `8 weeks`, `10 mg / 20 mg`, `14 days`, `26 weeks`, `39 weeks`, `450 ms / 470 ms`, `180 days`, `45 mg / 60 mg`, `0.5 g/dL`, `10.5 g/dL`, `13.0 / 8.0 g/dL`, `40% / 37% / 30%`, `1.13 million / 137,000`, `48 hours`, `12 times`, `65 kg`, `2 weeks`).
- **Unanswerable questions (`UNA-001`–`UNA-005`, 15 records):** 14/15 `approved` (safety, out-of-scope, ambiguous, and false-premise intents preserved); 1 `uncertain` (`UNA-001-te`: `'మార్పిడి'` vs `'ట్రాన్స్‌ఫ్యూజన్'` for platelet transfusion).
- **Remaining human-reviewer priorities:** (1) Competent `hi`/`te`/`hinglish` speakers should review all 23 non-approved records (`9` `needs_revision`, `14` `uncertain`); (2) English human review is still missing for `IMM-003` and `IMM-004` in `en_reviews.jsonl`.
