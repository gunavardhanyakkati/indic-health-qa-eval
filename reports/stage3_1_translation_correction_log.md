# Stage 3.1 — Multilingual Translation Correction Log

**Date:** 2026-12-11  
**Source Audit:** `data/eval/reviews/multilingual_ai_audit.jsonl` (unchanged) and `reports/multilingual_ai_validation_report.md`.  
**Pre-Correction Backup:** `data/eval/questions_stage2_pre_translation_fix.jsonl`  
**Target Dataset:** `data/eval/questions.jsonl`

> [!IMPORTANT]
> - Exactly **9** `needs_revision` records were updated (only their `question` field).
> - All 50 English questions, all `gold_answer` fields, all 14 `uncertain` records, and all 127 AI-approved records remain unchanged.
> - All 200 records retain `review_status: "pending_human_validation"` (not marked human-verified).

---

## Corrected Records (9)

1. **`IMM-007-hi`** (`base_id: IMM-007`, `language: hi`)
   - **Reason:** Avoids colliding `'पूर्ण टीकाकरण'` (used for *Full Immunization* in `IMM-006-hi`) with *Complete Immunization*.
   - **Original:** उम्र के संदर्भ में 'पूर्ण टीकाकरण' (Complete Immunization) 'FIC प्लस' से किस प्रकार भिन्न है?
   - **Corrected:** उम्र के संदर्भ में 'कंप्लीट इम्यूनाइजेशन' (Complete Immunization) 'FIC प्लस' से किस प्रकार भिन्न है?

2. **`IMM-015-te`** (`base_id: IMM-015`, `language: te`)
   - **Reason:** Replaces `'శిశువుకు'` (*infant*) with `'పిల్లలకు'` (*child*, 1–5 years) and `'ఇవ్వకూడదు'` (*must not be given*) with `'వదిలివేయాలి'` (*omitted*).
   - **Original:** 1 నుండి 5 సంవత్సరాల మధ్య వయస్సు గల టీకాలు వేయని శిశువుకు ఏ టీకాలు ఇవ్వాలి మరియు ఏ టీకాలు ఇవ్వకూడదు?
   - **Corrected:** 1 నుండి 5 సంవత్సరాల మధ్య వయస్సు గల టీకాలు వేయని పిల్లలకు ఏ టీకాలు ఇవ్వాలి మరియు ఏ టీకాలను వదిలివేయాలి?

3. **`DRTB-004-hi`** (`base_id: DRTB-004`, `language: hi`)
   - **Reason:** Replaces `'मतभेद'` (*disagreement*) with `'निषेध'` (*contraindications*).
   - **Original:** BPaLM रेजीमेन के लिए मुख्य बहिष्करण मानदंड (exclusion criteria) और मतभेद (contraindications) क्या हैं?
   - **Corrected:** BPaLM रेजीमेन के लिए मुख्य बहिष्करण मानदंड (exclusion criteria) और निषेध (contraindications) क्या हैं?

4. **`AMB-002-hi`** (`base_id: AMB-002`, `language: hi`)
   - **Reason:** Restores `'सिरप'` (*syrup*) and replaces `'नियम'` (*rule*) with `'उपचार-पद्धति (regimen)'`.
   - **Original:** 6–59 महीने के बच्चों के लिए रोगनिरोधी (prophylactic) IFA की खुराक और नियम क्या है?
   - **Corrected:** 6–59 महीने के बच्चों के लिए रोगनिरोधी (prophylactic) IFA सिरप की खुराक और उपचार-पद्धति (regimen) क्या है?

5. **`AMB-004-hi`** (`base_id: AMB-004`, `language: hi`)
   - **Reason:** Replaces `'नियम'` (*rule*) with `'खुराक व्यवस्था (regimen)'`.
   - **Original:** 10–19 वर्ष के किशोरों के लिए किस रोगनिरोधी IFA नियम की सिफारिश की गई है?
   - **Corrected:** 10–19 वर्ष के किशोरों के लिए किस रोगनिरोधी IFA खुराक व्यवस्था (regimen) की सिफारिश की गई है?

6. **`WHOA-002-hi`** (`base_id: WHOA-002`, `language: hi`)
   - **Reason:** Aligns Hindi question with Stage 2 updated `WHOA-002-en` (covering both common/non-specific and severe anaemia symptoms).
   - **Original:** WHO तथ्य पत्रक में एनीमिया के कौन से सामान्य लक्षण और संकेत सूचीबद्ध हैं?
   - **Corrected:** WHO तथ्य पत्रक में एनीमिया के कौन से लक्षण और संकेत (सामान्य/गैर-विशिष्ट लक्षण और गंभीर एनीमिया के लक्षण सहित) सूचीबद्ध हैं?

7. **`WHOA-002-te`** (`base_id: WHOA-002`, `language: te`)
   - **Reason:** Aligns Telugu question with Stage 2 updated `WHOA-002-en` (covering both common/non-specific and severe anaemia symptoms).
   - **Original:** WHO ఫ్యాక్ట్ షీట్‌లో అనీమియా యొక్క సాధారణ లక్షణాలు మరియు సంకేతాలు ఏమిటి?
   - **Corrected:** WHO ఫ్యాక్ట్ షీట్‌లో అనీమియా యొక్క ఏ లక్షణాలు మరియు సంకేతాలు (సాధారణ/నాన్-స్పెసిఫిక్ లక్షణాలు మరియు తీవ్రమైన అనీమియా లక్షణాలతో సహా) జాబితా చేయబడ్డాయి?

8. **`WHOA-002-hinglish`** (`base_id: WHOA-002`, `language: hinglish`)
   - **Reason:** Aligns Hinglish question with Stage 2 updated `WHOA-002-en` (distinguishing common/non-specific and severe anaemia symptoms).
   - **Original:** WHO fact sheet mein anaemia ke kaun se common signs aur symptoms bataye gaye hain?
   - **Corrected:** WHO fact sheet mein anaemia ke kaun se signs aur symptoms (common/non-specific symptoms aur severe anaemia symptoms sahit) bataye gaye hain?

9. **`WHOA-005-hinglish`** (`base_id: WHOA-005`, `language: hinglish`)
   - **Reason:** Removes inserted `'ek saath'` (*taking together*) that was absent from the English question and introduced a leading premise.
   - **Original:** Calcium aur iron supplements ek saath lene ke baare mein WHO fact sheet kya advice deta hai?
   - **Corrected:** Calcium aur iron supplements lene ke baare mein WHO fact sheet kya advice deta hai?
