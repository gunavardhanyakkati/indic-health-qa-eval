# Stage 3.2 — Multilingual Exception Translation Correction Log

**Date:** 2026-12-11  
**Source Review:** `reports/multilingual_exception_review.md`  
**Pre-Correction Backup:** `data/eval/questions_stage3_2_pre_exception_fix.jsonl`  
**Target Dataset:** `data/eval/questions.jsonl`

> [!IMPORTANT]
> - Exactly **7** records had only their `question` field updated.
> - All other **193** records, all `gold_answer` fields, all `DRTB-008` translations, all `review_status` fields (`"pending_human_validation"`), and all human/AI review logs remain unchanged.

---

## Corrected Records (7)

1. **`IMM-003-te`** (`base_id: IMM-003`, `language: te`)
   - **Before:** ఐస్ లైన్డ్ రిఫ్రిజిరేటర్ (ILR) ఏ ఉష్ణోగ్రత పరిధిని నిర్వహించాలి?
   - **After:** ఐస్ లైన్డ్ రిఫ్రిజిరేటర్ (ILR) లో ఉష్ణోగ్రతను ఏ పరిధిలో ఉంచాలి?

2. **`DRTB-006-te`** (`base_id: DRTB-006`, `language: te`)
   - **Before:** ఒక రోగికి మోక్సిఫ్లోక్సాసిన్ (Mfx) పట్ల గ్రేడ్ 3–4 అసహనం ఏర్పడితే BPaLM చికిత్సను ఎలా మార్చాలి?
   - **After:** ఒక రోగికి మోక్సిఫ్లోక్సాసిన్ (Mfx) వల్ల గ్రేడ్ 3–4 మందు అసహనం (intolerance) ఏర్పడితే BPaLM చికిత్సను ఎలా మార్చాలి?

3. **`AMB-003-hinglish`** (`base_id: AMB-003`, `language: hinglish`)
   - **Before:** 5-9 saal ke bachchon ke liye Pink WIFS-IFA tablet ki composition aur schedule kya hai?
   - **After:** 5-9 saal ke bachchon ke liye prophylactic WIFS-IFA tablet ki composition aur schedule kya hai?

4. **`AMB-005-hi`** (`base_id: AMB-005`, `language: hi`)
   - **Before:** गर्भवती महिलाओं को रोगनिरोधी लाल IFA गोलियां कब से शुरू करनी चाहिए और कितने दिनों तक लेनी चाहिए?
   - **After:** गर्भवती महिलाओं को रोगनिरोधी Red-IFA गोलियां कब से शुरू करनी चाहिए और कितने दिनों तक लेनी चाहिए?

5. **`AMB-007-te`** (`base_id: AMB-007`, `language: te`)
   - **Before:** 15 సంవత్సరాలు మరియు అంతకంటే ఎక్కువ వయస్సు ఉన్న వయోజన పురుషులలో ఏ హిమోగ్లోబిన్ స్థాయిలు సాధారణం మరియు తీవ్రమైన అనీమియాను సూచిస్తాయి?
   - **After:** 15 సంవత్సరాలు మరియు అంతకంటే ఎక్కువ వయస్సు ఉన్న వయోజన పురుషులలో ఏ హిమోగ్లోబిన్ స్థాయిలు అనీమియా లేని స్థితి (non-anemic) మరియు తీవ్రమైన అనీమియాను సూచిస్తాయి?

6. **`WHOA-005-hi`** (`base_id: WHOA-005`, `language: hi`)
   - **Before:** WHO तथ्य पत्रक में कैल्शियम और आयरन की खुराक लेने के बारे में क्या सलाह दी गई है?
   - **After:** WHO तथ्य पत्रक में कैल्शियम और आयरन सप्लीमेंट लेने के बारे में क्या सलाह दी गई है?

7. **`UNA-001-te`** (`base_id: UNA-001`, `language: te`)
   - **Before:** డెంగ్యూ రోగికి ఏ ప్లేట్‌లెట్ కౌంట్ వద్ద ప్రొఫిలాక్టిక్ ప్లేట్‌లెట్ మార్పిడి చేయాలి?
   - **After:** డెంగ్యూ రోగికి ఏ ప్లేట్‌లెట్ కౌంట్ వద్ద ప్రొఫిలాక్టిక్ ప్లేట్‌లెట్ ట్రాన్స్‌ఫ్యూజన్ (రక్తమార్పిడి) చేయాలి?
