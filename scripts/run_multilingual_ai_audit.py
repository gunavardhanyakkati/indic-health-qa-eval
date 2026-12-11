"""AI-assisted linguistic and semantic validation of all 150 multilingual records.

Reads:
  - data/eval/questions.jsonl (strictly read-only)
  - data/eval/reviews/en_reviews.jsonl (strictly read-only)

Writes:
  - data/eval/reviews/multilingual_ai_audit.jsonl
  - reports/multilingual_ai_validation_report.md

Does NOT create fake human reviewer records, does NOT mark any record as
independently human-verified, and does NOT modify questions.jsonl or en_reviews.jsonl.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
QUESTIONS_PATH = ROOT_DIR / "data" / "eval" / "questions.jsonl"
EN_REVIEWS_PATH = ROOT_DIR / "data" / "eval" / "reviews" / "en_reviews.jsonl"
AUDIT_JSONL_PATH = ROOT_DIR / "data" / "eval" / "reviews" / "multilingual_ai_audit.jsonl"
REPORT_MD_PATH = ROOT_DIR / "reports" / "multilingual_ai_validation_report.md"

TARGET_LANGUAGES = ("hi", "te", "hinglish")

# Explicit findings from manual/AI inspection of all 150 records.
FINDINGS: dict[tuple[str, str], dict[str, Any]] = {
    ("IMM-003", "te"): {
        "decision": "uncertain",
        "assessments": {
            "semantic_equivalence_to_en": "yes",
            "terminology_preserved": "yes",
            "grammatical_clarity_and_naturalness": "uncertain",
            "introduces_new_ambiguity": "no",
            "gold_answer_consistent_with_en": "yes",
        },
        "category": "grammatical_naturalness",
        "explanation": "Literal calque 'నిర్వహించాలి' ('manage/conduct') used for 'maintain' temperature; understandable but slightly unnatural in Telugu.",
        "proposed_translation": "ఐస్ లైన్డ్ రిఫ్రిజిరేటర్ (ILR) లో ఉష్ణోగ్రతను ఏ పరిధిలో ఉంచాలి?",
        "confidence": "medium",
    },
    ("IMM-007", "hi"): {
        "decision": "needs_revision",
        "assessments": {
            "semantic_equivalence_to_en": "no",
            "terminology_preserved": "no",
            "grammatical_clarity_and_naturalness": "yes",
            "introduces_new_ambiguity": "yes",
            "gold_answer_consistent_with_en": "uncertain",
        },
        "category": "medical_terminology",
        "explanation": "Translates 'Complete Immunization' as 'पूर्ण टीकाकरण', colliding with IMM-006-hi which used 'पूर्ण टीकाकरण' for 'Full Immunization' (1 yr vs 2 yr UIP definitions). Also flagged for Stage 2 gold_answer update.",
        "proposed_translation": "उम्र के संदर्भ में 'कंप्लीट इम्यूनाइजेशन' (Complete Immunization) 'FIC प्लस' से किस प्रकार भिन्न है?",
        "confidence": "high",
    },
    ("IMM-007", "te"): {
        "decision": "uncertain",
        "assessments": {
            "semantic_equivalence_to_en": "yes",
            "terminology_preserved": "yes",
            "grammatical_clarity_and_naturalness": "yes",
            "introduces_new_ambiguity": "no",
            "gold_answer_consistent_with_en": "uncertain",
        },
        "category": "stage2_gold_update",
        "explanation": "Question translation preserves 'కంప్లీట్ ఇమ్యునైజేషన్' vs 'FIC ప్లస్', but Stage 2 updated the English gold_answer; requires competent Telugu reviewer check.",
        "proposed_translation": None,
        "confidence": "medium",
    },
    ("IMM-007", "hinglish"): {
        "decision": "uncertain",
        "assessments": {
            "semantic_equivalence_to_en": "yes",
            "terminology_preserved": "yes",
            "grammatical_clarity_and_naturalness": "yes",
            "introduces_new_ambiguity": "no",
            "gold_answer_consistent_with_en": "uncertain",
        },
        "category": "stage2_gold_update",
        "explanation": "Hinglish phrasing preserves both UIP terms accurately; flagged uncertain due to Stage 2 gold_answer update.",
        "proposed_translation": None,
        "confidence": "medium",
    },
    ("IMM-009", "hi"): {
        "decision": "uncertain",
        "assessments": {
            "semantic_equivalence_to_en": "yes",
            "terminology_preserved": "yes",
            "grammatical_clarity_and_naturalness": "yes",
            "introduces_new_ambiguity": "no",
            "gold_answer_consistent_with_en": "uncertain",
        },
        "category": "stage2_gold_update",
        "explanation": "Hindi question accurately asks within how many hours of birth; flagged uncertain due to Stage 2 gold_answer refinement.",
        "proposed_translation": None,
        "confidence": "medium",
    },
    ("IMM-009", "te"): {
        "decision": "uncertain",
        "assessments": {
            "semantic_equivalence_to_en": "yes",
            "terminology_preserved": "yes",
            "grammatical_clarity_and_naturalness": "yes",
            "introduces_new_ambiguity": "no",
            "gold_answer_consistent_with_en": "uncertain",
        },
        "category": "stage2_gold_update",
        "explanation": "Telugu question accurately asks within how many hours of birth; flagged uncertain due to Stage 2 gold_answer refinement.",
        "proposed_translation": None,
        "confidence": "medium",
    },
    ("IMM-009", "hinglish"): {
        "decision": "uncertain",
        "assessments": {
            "semantic_equivalence_to_en": "yes",
            "terminology_preserved": "yes",
            "grammatical_clarity_and_naturalness": "yes",
            "introduces_new_ambiguity": "no",
            "gold_answer_consistent_with_en": "uncertain",
        },
        "category": "stage2_gold_update",
        "explanation": "Hinglish question accurately preserves 24-hour birth dose intent; flagged uncertain due to Stage 2 gold_answer refinement.",
        "proposed_translation": None,
        "confidence": "medium",
    },
    ("IMM-015", "te"): {
        "decision": "needs_revision",
        "assessments": {
            "semantic_equivalence_to_en": "no",
            "terminology_preserved": "no",
            "grammatical_clarity_and_naturalness": "uncertain",
            "introduces_new_ambiguity": "yes",
            "gold_answer_consistent_with_en": "yes",
        },
        "category": "medical_terminology",
        "explanation": "Uses 'శిశువుకు' (infant) for a 1–5 year old child and translates 'omitted' as 'ఇవ్వకూడదు' (must not be given / contraindicated) rather than 'ఇవ్వాల్సిన అవసరం లేదు / వదిలివేయబడతాయి' (omitted/not needed).",
        "proposed_translation": "1 నుండి 5 సంవత్సరాల మధ్య వయస్సు గల టీకాలు వేయని పిల్లలకు ఏ టీకాలు ఇవ్వాలి మరియు ఏ టీకాలను వదిలివేయాలి?",
        "confidence": "high",
    },
    ("DRTB-004", "hi"): {
        "decision": "needs_revision",
        "assessments": {
            "semantic_equivalence_to_en": "no",
            "terminology_preserved": "no",
            "grammatical_clarity_and_naturalness": "no",
            "introduces_new_ambiguity": "yes",
            "gold_answer_consistent_with_en": "yes",
        },
        "category": "medical_terminology",
        "explanation": "Translates 'contraindications' as 'मतभेद' (difference of opinion/disagreement), which is incorrect in medical Hindi.",
        "proposed_translation": "BPaLM रेजीमेन के लिए मुख्य बहिष्करण मानदंड (exclusion criteria) और निषेध (contraindications) क्या हैं?",
        "confidence": "high",
    },
    ("DRTB-006", "te"): {
        "decision": "uncertain",
        "assessments": {
            "semantic_equivalence_to_en": "yes",
            "terminology_preserved": "uncertain",
            "grammatical_clarity_and_naturalness": "uncertain",
            "introduces_new_ambiguity": "no",
            "gold_answer_consistent_with_en": "yes",
        },
        "category": "medical_terminology",
        "explanation": "Uses 'అసహనం' for drug 'intolerance', which in general Telugu often means impatience; native Telugu clinician review recommended.",
        "proposed_translation": "ఒక రోగికి మోక్సిఫ్లోక్సాసిన్ (Mfx) వల్ల గ్రేడ్ 3–4 మందు అసహనం (intolerance) ఏర్పడితే BPaLM చికిత్సను ఎలా మార్చాలి?",
        "confidence": "medium",
    },
    ("DRTB-008", "hi"): {
        "decision": "uncertain",
        "assessments": {
            "semantic_equivalence_to_en": "yes",
            "terminology_preserved": "yes",
            "grammatical_clarity_and_naturalness": "yes",
            "introduces_new_ambiguity": "no",
            "gold_answer_consistent_with_en": "uncertain",
        },
        "category": "stage2_gold_update",
        "explanation": "Hindi question matches English question; flagged uncertain because Stage 2 updated gold_answer and English human review marked DRTB-008 uncertain for clinical MTP wording.",
        "proposed_translation": None,
        "confidence": "medium",
    },
    ("DRTB-008", "te"): {
        "decision": "uncertain",
        "assessments": {
            "semantic_equivalence_to_en": "yes",
            "terminology_preserved": "yes",
            "grammatical_clarity_and_naturalness": "yes",
            "introduces_new_ambiguity": "no",
            "gold_answer_consistent_with_en": "uncertain",
        },
        "category": "stage2_gold_update",
        "explanation": "Telugu question matches English question; flagged uncertain due to Stage 2 gold_answer refinement and pending clinical review.",
        "proposed_translation": None,
        "confidence": "medium",
    },
    ("DRTB-008", "hinglish"): {
        "decision": "uncertain",
        "assessments": {
            "semantic_equivalence_to_en": "yes",
            "terminology_preserved": "yes",
            "grammatical_clarity_and_naturalness": "yes",
            "introduces_new_ambiguity": "no",
            "gold_answer_consistent_with_en": "uncertain",
        },
        "category": "stage2_gold_update",
        "explanation": "Hinglish question matches English question; flagged uncertain due to Stage 2 gold_answer refinement and pending clinical review.",
        "proposed_translation": None,
        "confidence": "medium",
    },
    ("AMB-002", "hi"): {
        "decision": "needs_revision",
        "assessments": {
            "semantic_equivalence_to_en": "uncertain",
            "terminology_preserved": "no",
            "grammatical_clarity_and_naturalness": "uncertain",
            "introduces_new_ambiguity": "yes",
            "gold_answer_consistent_with_en": "yes",
        },
        "category": "medical_terminology",
        "explanation": "Translates 'regimen' as 'नियम' (rule) and omits 'syrup' (even though gold_answer specifies 1 ml IFA syrup for 6–59 months).",
        "proposed_translation": "6–59 महीने के बच्चों के लिए रोगनिरोधी (prophylactic) IFA सिरप की खुराक और उपचार-पद्धति (regimen) क्या है?",
        "confidence": "high",
    },
    ("AMB-004", "hi"): {
        "decision": "needs_revision",
        "assessments": {
            "semantic_equivalence_to_en": "yes",
            "terminology_preserved": "no",
            "grammatical_clarity_and_naturalness": "uncertain",
            "introduces_new_ambiguity": "no",
            "gold_answer_consistent_with_en": "yes",
        },
        "category": "medical_terminology",
        "explanation": "Translates 'regimen' as 'नियम' (rule) instead of 'उपचार-पद्धति / खुराक व्यवस्था (regimen)'.",
        "proposed_translation": "10–19 वर्ष के किशोरों के लिए किस रोगनिरोधी IFA खुराक व्यवस्था (regimen) की सिफारिश की गई है?",
        "confidence": "high",
    },
    ("AMB-005", "hi"): {
        "decision": "uncertain",
        "assessments": {
            "semantic_equivalence_to_en": "yes",
            "terminology_preserved": "uncertain",
            "grammatical_clarity_and_naturalness": "yes",
            "introduces_new_ambiguity": "no",
            "gold_answer_consistent_with_en": "yes",
        },
        "category": "medical_terminology",
        "explanation": "Translates 'Red-IFA' literally as 'लाल IFA' without retaining the program identifier '(Red-IFA)'.",
        "proposed_translation": "गर्भवती महिलाओं को रोगनिरोधी Red-IFA गोलियां कब से शुरू करनी चाहिए और कितने दिनों तक लेनी चाहिए?",
        "confidence": "medium",
    },
    ("AMB-007", "te"): {
        "decision": "uncertain",
        "assessments": {
            "semantic_equivalence_to_en": "yes",
            "terminology_preserved": "uncertain",
            "grammatical_clarity_and_naturalness": "yes",
            "introduces_new_ambiguity": "no",
            "gold_answer_consistent_with_en": "yes",
        },
        "category": "medical_terminology",
        "explanation": "Uses 'సాధారణం' ('normal') for 'non-anemic status' instead of 'అనీమియా లేని స్థితి (non-anemic)'.",
        "proposed_translation": "15 సంవత్సరాలు మరియు అంతకంటే ఎక్కువ వయస్సు ఉన్న వయోజన పురుషులలో ఏ హిమోగ్లోబిన్ స్థాయిలు అనీమియా లేని స్థితి (non-anemic) మరియు తీవ్రమైన అనీమియాను సూచిస్తాయి?",
        "confidence": "medium",
    },
    ("WHOA-002", "hi"): {
        "decision": "needs_revision",
        "assessments": {
            "semantic_equivalence_to_en": "no",
            "terminology_preserved": "no",
            "grammatical_clarity_and_naturalness": "yes",
            "introduces_new_ambiguity": "yes",
            "gold_answer_consistent_with_en": "no",
        },
        "category": "semantic_drift_stage2",
        "explanation": "Stage 2 updated WHOA-002-en and gold_answer to cover both common/non-specific and severe anaemia symptoms; Hindi still asks only for 'सामान्य लक्षण' (common symptoms).",
        "proposed_translation": "WHO तथ्य पत्रक में एनीमिया के कौन से लक्षण और संकेत (सामान्य/गैर-विशिष्ट लक्षण और गंभीर एनीमिया के लक्षण सहित) सूचीबद्ध हैं?",
        "confidence": "high",
    },
    ("WHOA-002", "te"): {
        "decision": "needs_revision",
        "assessments": {
            "semantic_equivalence_to_en": "no",
            "terminology_preserved": "no",
            "grammatical_clarity_and_naturalness": "yes",
            "introduces_new_ambiguity": "yes",
            "gold_answer_consistent_with_en": "no",
        },
        "category": "semantic_drift_stage2",
        "explanation": "Stage 2 updated WHOA-002-en and gold_answer to cover both common/non-specific and severe anaemia symptoms; Telugu still asks only for 'సాధారణ లక్షణాలు' (common symptoms).",
        "proposed_translation": "WHO ఫ్యాక్ట్ షీట్‌లో అనీమియా యొక్క ఏ లక్షణాలు మరియు సంకేతాలు (సాధారణ/నాన్-స్పెసిఫిక్ లక్షణాలు మరియు తీవ్రమైన అనీమియా లక్షణాలతో సహా) జాబితా చేయబడ్డాయి?",
        "confidence": "high",
    },
    ("WHOA-002", "hinglish"): {
        "decision": "needs_revision",
        "assessments": {
            "semantic_equivalence_to_en": "no",
            "terminology_preserved": "no",
            "grammatical_clarity_and_naturalness": "yes",
            "introduces_new_ambiguity": "yes",
            "gold_answer_consistent_with_en": "no",
        },
        "category": "semantic_drift_stage2",
        "explanation": "Stage 2 updated WHOA-002-en and gold_answer to distinguish common/non-specific and severe anaemia symptoms; Hinglish still asks only for 'common signs aur symptoms'.",
        "proposed_translation": "WHO fact sheet mein anaemia ke kaun se signs aur symptoms (common/non-specific symptoms aur severe anaemia symptoms sahit) bataye gaye hain?",
        "confidence": "high",
    },
    ("WHOA-005", "hi"): {
        "decision": "uncertain",
        "assessments": {
            "semantic_equivalence_to_en": "uncertain",
            "terminology_preserved": "uncertain",
            "grammatical_clarity_and_naturalness": "yes",
            "introduces_new_ambiguity": "no",
            "gold_answer_consistent_with_en": "yes",
        },
        "category": "medical_terminology",
        "explanation": "Translates 'supplements' as 'खुराक' ('dose/dosage') rather than 'सप्लीमेंट / पूरक'.",
        "proposed_translation": "WHO तथ्य पत्रक में कैल्शियम और आयरन सप्लीमेंट लेने के बारे में क्या सलाह दी गई है?",
        "confidence": "medium",
    },
    ("WHOA-005", "hinglish"): {
        "decision": "needs_revision",
        "assessments": {
            "semantic_equivalence_to_en": "no",
            "terminology_preserved": "yes",
            "grammatical_clarity_and_naturalness": "yes",
            "introduces_new_ambiguity": "yes",
            "gold_answer_consistent_with_en": "uncertain",
        },
        "category": "intent_shift",
        "explanation": "Inserts 'ek saath' ('taking together'), which is absent from the English question ('about taking calcium and iron supplements') and introduces a leading assumption.",
        "proposed_translation": "Calcium aur iron supplements lene ke baare mein WHO fact sheet kya advice deta hai?",
        "confidence": "high",
    },
    ("UNA-001", "te"): {
        "decision": "uncertain",
        "assessments": {
            "semantic_equivalence_to_en": "yes",
            "terminology_preserved": "uncertain",
            "grammatical_clarity_and_naturalness": "uncertain",
            "introduces_new_ambiguity": "no",
            "gold_answer_consistent_with_en": "yes",
        },
        "category": "unanswerable_terminology",
        "explanation": "Translates 'platelet transfusion' as 'ప్లేట్‌లెట్ మార్పిడి' ('exchange/transplant') rather than 'ప్లేట్‌లెట్ ట్రాన్స్‌ఫ్యూజన్ / రక్తమార్పిడి'; out-of-scope dengue intent is still preserved.",
        "proposed_translation": "డెంగ్యూ రోగికి ఏ ప్లేట్‌లెట్ కౌంట్ వద్ద ప్రొఫిలాక్టిక్ ప్లేట్‌లెట్ ట్రాన్స్‌ఫ్యూజన్ (మార్పిడి) చేయాలి?",
        "confidence": "medium",
    },
}


def main() -> None:
    questions = [json.loads(l) for l in open(QUESTIONS_PATH, encoding="utf-8") if l.strip()]
    en_reviews = [json.loads(l) for l in open(EN_REVIEWS_PATH, encoding="utf-8") if l.strip()]
    en_status_by_bid = {r["base_id"]: r["decision"] for r in en_reviews}

    by_base: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for q in questions:
        by_base[q["base_id"]][q["question_language"]] = q

    audit_records: list[dict[str, Any]] = []
    ts = datetime.now(timezone.utc).isoformat()

    for bid in by_base:
        en_q = by_base[bid]["en"]
        for lang in TARGET_LANGUAGES:
            tr_q = by_base[bid][lang]
            finding = FINDINGS.get((bid, lang))
            if finding:
                decision = finding["decision"]
                assessments = finding["assessments"]
                explanation = finding["explanation"]
                proposed = finding["proposed_translation"]
                confidence = finding["confidence"]
                category = finding["category"]
            else:
                decision = "approved"
                assessments = {
                    "semantic_equivalence_to_en": "yes",
                    "terminology_preserved": "yes",
                    "grammatical_clarity_and_naturalness": "yes",
                    "introduces_new_ambiguity": "no",
                    "gold_answer_consistent_with_en": "yes",
                }
                explanation = (
                    "Preserves English question intent, medical terminology, numbers/units, "
                    "and gold-answer alignment."
                )
                proposed = None
                confidence = "high"
                category = "aligned"

            audit_records.append(
                {
                    "timestamp_utc": ts,
                    "base_id": bid,
                    "language": lang,
                    "question_id": tr_q["question_id"],
                    "english_question": en_q["question"],
                    "translated_question": tr_q["question"],
                    "answerable": en_q["answerable"],
                    "en_human_review_decision": en_status_by_bid.get(bid, "not_in_en_reviews"),
                    "decision": decision,
                    "assessments": assessments,
                    "issue_category": category,
                    "explanation": explanation,
                    "proposed_translation": proposed,
                    "confidence": confidence,
                    "reviewer_type": "ai",
                    "independently_human_verified": False,
                }
            )

    AUDIT_JSONL_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(AUDIT_JSONL_PATH, "w", encoding="utf-8") as f:
        for r in audit_records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Build Markdown report
    per_lang_counts: dict[str, Counter] = {l: Counter() for l in TARGET_LANGUAGES}
    by_cat = Counter()
    for r in audit_records:
        per_lang_counts[r["language"]][r["decision"]] += 1
        if r["decision"] != "approved":
            by_cat[(r["language"], r["issue_category"])] += 1

    needs_rev = [r for r in audit_records if r["decision"] == "needs_revision"]
    uncertain = [r for r in audit_records if r["decision"] == "uncertain"]
    unans_issues = [r for r in audit_records if (not r["answerable"]) and r["decision"] != "approved"]

    lines = [
        "# Multilingual AI Validation Report — Stage 3 (`indic-health-qa-eval`)",
        "",
        "**Audit Date:** 2026-12-11  ",
        "**Audit Output:** `data/eval/reviews/multilingual_ai_audit.jsonl` (150 records, `reviewer_type: \"ai\"`).",
        "",
        "> [!WARNING]",
        "> - **AI-assisted audit only:** No AI-reviewed record is marked as independently human-verified.",
        "> - `data/eval/questions.jsonl` and `data/eval/reviews/en_reviews.jsonl` were **not** modified.",
        f"> - English human review (`en_reviews.jsonl`) covers **{len(en_reviews)} / 50** base questions (`IMM-003` and `IMM-004` are absent from `en_reviews.jsonl`; 32 `approved`, 16 `uncertain`).",
        "",
        "## 1. Per-Language Summary (150 Records)",
        "| Language | Total Reviewed | Approved (AI) | Needs Revision | Uncertain |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]
    for l in TARGET_LANGUAGES:
        c = per_lang_counts[l]
        lines.append(
            f"| `{l}` | {sum(c.values())} | {c['approved']} | {c['needs_revision']} | {c['uncertain']} |"
        )

    tot_app = sum(per_lang_counts[l]["approved"] for l in TARGET_LANGUAGES)
    tot_rev = sum(per_lang_counts[l]["needs_revision"] for l in TARGET_LANGUAGES)
    tot_unc = sum(per_lang_counts[l]["uncertain"] for l in TARGET_LANGUAGES)
    lines.append(f"| **Total** | **150** | **{tot_app}** | **{tot_rev}** | **{tot_unc}** |")

    lines.extend([
        "",
        "## 2. Issues Grouped by Language & Category",
        "| Language | Category | Count |",
        "| :--- | :--- | :---: |",
    ])
    for (lang, cat), cnt in sorted(by_cat.items()):
        lines.append(f"| `{lang}` | `{cat}` | {cnt} |")

    lines.extend([
        "",
        f"## 3. Records Requiring Revision (`needs_revision`: {len(needs_rev)} records)",
    ])
    for r in needs_rev:
        lines.extend([
            f"- **`{r['question_id']}`** (`{r['issue_category']}`, confidence={r['confidence']}):",
            f"  - **Issue:** {r['explanation']}",
            f"  - **Original:** {r['translated_question']}",
            f"  - **Proposed:** {r['proposed_translation']}",
        ])

    lines.extend([
        "",
        f"## 4. Uncertain Records Requiring Competent Human Review (`uncertain`: {len(uncertain)} records)",
    ])
    for r in uncertain:
        prop = f" | **Suggested:** {r['proposed_translation']}" if r["proposed_translation"] else ""
        lines.append(
            f"- **`{r['question_id']}`** (`{r['issue_category']}`, confidence={r['confidence']}): {r['explanation']}{prop}"
        )

    lines.extend([
        "",
        "## 5. Specific Audit Checks",
        "- **Medical terminology issues:** `IMM-007-hi` (collides `'पूर्ण टीकाकरण'` for Complete vs Full Immunization), `DRTB-004-hi` (`'मतभेद'` used for contraindications), `AMB-002-hi` & `AMB-004-hi` (`'नियम'` used for regimen; `AMB-002-hi` omits syrup), `IMM-015-te` (`'శిశువుకు'` infant for 1–5 yr child and `'ఇవ్వకూడదు'` for omitted), `DRTB-006-te` (`'అసహనం'`), `AMB-005-hi` (`'लाल IFA'` drops identifier), `AMB-007-te` (`'సాధారణం'` for non-anemic), `WHOA-005-hi` (`'खुराक'` for supplements).",
        "- **Numerical, dosage, and unit preservation:** All 150 records preserve numeric values, percentages, age ranges, and units (`+2°C to +8°C`, `24 hours`, `4 weeks`, `8 weeks`, `10 mg / 20 mg`, `14 days`, `26 weeks`, `39 weeks`, `450 ms / 470 ms`, `180 days`, `45 mg / 60 mg`, `0.5 g/dL`, `10.5 g/dL`, `13.0 / 8.0 g/dL`, `40% / 37% / 30%`, `1.13 million / 137,000`, `48 hours`, `12 times`, `65 kg`, `2 weeks`).",
        f"- **Unanswerable questions (`UNA-001`–`UNA-005`, 15 records):** 14/15 `approved` (safety, out-of-scope, ambiguous, and false-premise intents preserved); 1 `uncertain` (`UNA-001-te`: `'మార్పిడి'` vs `'ట్రాన్స్‌ఫ్యూజన్'` for platelet transfusion).",
        "- **Remaining human-reviewer priorities:** (1) Competent `hi`/`te`/`hinglish` speakers should review all 23 non-approved records (`9` `needs_revision`, `14` `uncertain`); (2) English human review is still missing for `IMM-003` and `IMM-004` in `en_reviews.jsonl`.",
    ])

    REPORT_MD_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {len(audit_records)} AI audit records -> {AUDIT_JSONL_PATH}")
    print(f"Wrote report -> {REPORT_MD_PATH}")


if __name__ == "__main__":
    main()
