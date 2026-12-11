"""Apply Stage 2 evidence and gold-answer corrections to data/eval/questions.jsonl.

Preserves:
  - review_status: "pending_human_validation" on all records
  - Original Hindi, Telugu, and Hinglish translations (flagged with
    translation_re_review_required=True when English question/gold_answer changes)
  - Unanswerable questions (UNA-001..UNA-005)
  - Pre-correction backup at data/eval/questions_v1_pre_correction.jsonl
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
QUESTIONS_PATH = ROOT_DIR / "data" / "eval" / "questions.jsonl"
BACKUP_PATH = ROOT_DIR / "data" / "eval" / "questions_v1_pre_correction.jsonl"

# Exact verbatim evidence_text and gold_answer/question updates for the 20 base IDs.
CORRECTIONS: dict[str, dict[str, Any]] = {
    # --- Group A: 14 incomplete evidence snippets ---
    "IMM-002": {
        "evidence_text": (
            "Zero-dose (operational & reporting purpose): Child who has not received first dose of Pentavalent vaccine by one year of age. "
            "... All Left out/ unimmunized children of one year age are Zero Dose children "
            "... Zero Dose children also include children, who received any other vaccines but not received Penta-1"
        ),
    },
    "IMM-011": {
        "evidence_text": (
            "Serious AEFI: An AEFI will be considered serious if it results in death, requires hospitalization,EVENTS results in persistent or significant disability/incapacity or congenital anomaly/birth defect or a cluster (two or more cases) of AEFIs occur in a geographical area or the AEFI evokes community concern. "
            "SERIOUS AEFIADVERSE • Death • Hospitalization • Clusters • Disability • Congenital anomaly/birth defect • Media reports/ community or parental concern"
        ),
    },
    "IMM-013": {
        "evidence_text": (
            "A Vitamin A bottle, once opened, should be used within 8 weeks. Write the date of ASKED opening on the bottle. It must be kept away from direct sunlight."
        ),
    },
    "DRTB-004": {
        "evidence_text": (
            "i. Person with age below 14 years ii. Person with documented resistance to Bdq, Lzd and/ or Pa. iii. Person with significant liver dysfunction [LFT (Liver enzymes and/ or total bilirubin); AST/ALT>3.0 x ULN and Total Bilirubin >2.0 x ULN] iv. People with severe forms of extrapulmonary-MDR-TB like CNS TB, spinal/ skeletal TB, or disseminated TB (miliary TB or TB with multiorgan involvement) v. Person with significant Cardiac conduction abnormalities in the heart- including structural heart disease, syncope, long QT syndrome, AV blocks, Reentry arrhythmias etc. "
            "... Baseline QTcF is >450 ms in males & QTcF is >470 ms in females in baseline ECG"
        ),
    },
    "DRTB-006": {
        "evidence_text": (
            "b. In case of grade 3-4 intolerance to Mfx, drop Mfx, complete the rest of the regimen as BPaL and extend the treatment up to 39 weeks. c. Extension of treatment upto 39 weeks should be done with strict clinical evaluation and smear and culture microbiological follow-up at monthly interval."
        ),
    },
    "DRTB-009": {
        "evidence_text": (
            "Failure outcome definitions for BPaLM: Failure will include i. The culture of sample collected at month 04 or later is positive for M.TB. ii. Amplification of resistance to B, Pa and or L iii. No clinical response iv. Discontinuation of B, Pa or Lzd because of intolerance, toxicity at any point of time v. In case of treatment interruptions, if after resuming the treatment may not be completed within 4 weeks of extension i.e., within 30 weeks or 43 weeks"
        ),
    },
    "DRTB-010": {
        "evidence_text": (
            "Symptoms/ signs of neuropathy: ●● Numbness, Burning, prickly (pins and needles) feelings in the feet ●● Feel hurt when bed covers touch the skin. ●● Inability to distinguish hot or cold water while bathing ●● Slipping off the footwear without knowledge ●● Inability to place his soles on the ground. ●● Frequent sores or ulcers on the feet. ●● Worsening of symptoms at night or increase in leg pain while walking"
        ),
    },
    "AMB-002": {
        "evidence_text": (
            "Biweekly, 1 ml Iron and Folic Acid syrup ... (Each ml contains 20 mg elemental Iron + 100 ... mcg)"
        ),
    },
    "AMB-003": {
        "evidence_text": (
            "Weekly, one Pink WIFS-IFA tablet ... (Each sugar coated tablet contains 45mg ... elemental Iron + 400 mcg Folic Acid)"
        ),
    },
    "AMB-004": {
        "evidence_text": (
            "Weekly, one Blue WIFS-IFA tablet ... (Each sugar coated tablet contains 60 mg ... elemental Iron + 500 mcg Folic Acid )"
        ),
    },
    "AMB-005": {
        "evidence_text": (
            "Daily one Red-IFA tablet for 180 days starting ... from the second trimester of pregnancy. ... (Each sugar coated tablet contains 60 mg ... elemental Iron + 500 mcg Folic Acid )"
        ),
    },
    "AMB-007": {
        "evidence_text": (
            "Age 15 years & above ... Non anemic 13.0 g/dL or higher ... Severe < 8.0 g/dl"
        ),
    },
    "AMB-010": {
        "evidence_text": (
            "Awareness – Understanding anemia, Hb levels, and its impact‣ Initial Action – Improved diet and uptake of IFA supplementation‣ Habit Formation – Regular practice supported by family/community through repeated‣ nudges Sustained Behaviour – Long-term adherence through continued engagement‣"
        ),
    },
    "WHOT-002": {
        "evidence_text": (
            "Certain conditions can increase a person’s risk for TB disease: diabetes (high blood sugar) weakened immune system (for example, from HIV) undernutrition tobacco use Regions English harmful use of alcohol."
        ),
    },

    # --- Group B: 6 substantive mismatches ---
    "IMM-004": {
        "evidence_text": (
            "Conditioning of frozen Icepacks: Icepacks come out of the freezer at a temperature of about -20°C. They need to be kept at room temperature for a period of time to allow the ice at the core of the icepack to rise to 0°C. "
            "... Conditioning of icepacks prevents freezing of vaccines during transport"
        ),
    },
    "IMM-005": {
        "evidence_text": (
            "Temperature recording from the CCE should be entered twice daily (including Sundays and holidays) by the cold-chain handler in the Temperature logbook (Fig 6.12)."
        ),
    },
    "IMM-007": {
        "gold_answer": (
            "FIC plus refers to a child who has received all vaccines given in the Universal Immunization Programme (UIP) by one year of age, whereas Complete Immunization refers to a child who has received all UIP vaccines by two years of age."
        ),
        "evidence_text": (
            "FIC plus: Child who has received all the vaccines given in the Universal Immunization Programme (UIP) by one year of age. Complete Immunization: Child who has received all the vaccines given in the Universal Immunization Programme (UIP) by two years of age."
        ),
        "re_review_translations": True,
    },
    "IMM-009": {
        "gold_answer": (
            "Within 24 hours of birth (followed by completing the Pentavalent vaccine dose schedule as per the immunization schedule)."
        ),
        "evidence_text": (
            "By vaccinating children with Hepatitis B vaccine birth dose within 24 hrs of birth and completing the Pentavalent vaccine (which also contains Hep B vaccine) dose schedule as per the immunization schedule."
        ),
        "re_review_translations": True,
    },
    "DRTB-008": {
        "gold_answer": (
            "In general, the BPaLM regimen recommendation does not apply to pregnant and breastfeeding women, and pretomanid (Pa) is not recommended during lactation unless the mother is willing to replace breastfeeding with formula feed. However, BPaLM may be considered in pregnant women at <20 or <24 weeks gestation who are willing to undergo medical termination of pregnancy (MTP) as per the latest MTP gazette notification / MTP (Amendment) Act, 2021; otherwise, or after 24 weeks gestation, a 9–11 month shorter oral or 18–20 month longer oral regimen should be used in consultation with an obstetrician."
        ),
        "evidence_text": (
            "Pa is not recommended during the lactating period unless the mother is willing to replace breastfeeding with formula feed. Thus, the recommendation of the BPaLM regimen doesn’t apply to pregnant and breastfeeding women. "
            "... 1. BPaLM regimen may be considered if the pregnant women with <20 or <24 weeks gestation and who is willing for medical termination of pregnancy (as per latest MTP gazette notification) "
            "... If she is unwilling for MTP or has a pregnancy > 24 weeks duration, she needs to be treated with or shifted from BPaLM (if already initiated), based on eligibility and in the given order of preference, to 9-11 month shorter oral MDR/ RR-TB regimen or longer oral M/XDR-TB regimen."
        ),
        "re_review_translations": True,
    },
    "WHOA-002": {
        "en_question": (
            "What signs and symptoms of anaemia (including common/non-specific symptoms and severe anaemia symptoms) are listed in the WHO fact sheet?"
        ),
        "gold_answer": (
            "Overview symptoms include fatigue, reduced physical work capacity, and shortness of breath. Common and non-specific symptoms include tiredness, dizziness or feeling light-headed, cold hands and feet, headache, and shortness of breath (especially upon exertion). Severe anaemia symptoms include pale mucous membranes (in the mouth, nose, etc.), pale skin and under the fingernails, rapid breathing and heart rate, dizziness when standing up, and bruising more easily."
        ),
        "evidence_text": (
            "Anaemia causes symptoms such as fatigue, reduced physical work capacity, and shortness of breath. ... Common and non-specific symptoms of anaemia include: tiredness dizziness or feeling light-headed cold hands and feet headache shortness of breath, especially upon exertion. Severe anaemia can cause more serious symptoms including: pale mucous membranes (in the mouth, nose etc.) "
            "... pale skin and under the fingernails rapid breathing and heart rate dizziness when standing up bruising more easily."
        ),
        "re_review_translations": True,
    },
}


def main() -> None:
    if not BACKUP_PATH.exists():
        shutil.copy2(QUESTIONS_PATH, BACKUP_PATH)
        print(f"Backed up original dataset -> {BACKUP_PATH}")

    records = [json.loads(l) for l in open(QUESTIONS_PATH, encoding="utf-8") if l.strip()]

    modified_records = 0
    modified_gold = 0
    modified_evidence = 0
    re_review_base_ids: set[str] = set()

    for rec in records:
        bid = rec["base_id"]
        if bid not in CORRECTIONS:
            continue
        corr = CORRECTIONS[bid]
        modified_records += 1

        if "evidence_text" in corr and rec["evidence_text"] != corr["evidence_text"]:
            rec["evidence_text"] = corr["evidence_text"]
            modified_evidence += 1

        if "gold_answer" in corr and rec["gold_answer"] != corr["gold_answer"]:
            rec["gold_answer"] = corr["gold_answer"]
            modified_gold += 1

        if rec["question_language"] == "en" and "en_question" in corr:
            rec["question"] = corr["en_question"]

        if corr.get("re_review_translations") and rec["question_language"] != "en":
            rec["translation_re_review_required"] = True
            re_review_base_ids.add(bid)

        # Ensure review_status stays pending_human_validation
        rec["review_status"] = "pending_human_validation"

    with open(QUESTIONS_PATH, "w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print(f"Modified records: {modified_records}")
    print(f"Modified evidence snippets: {modified_evidence}")
    print(f"Modified gold answers: {modified_gold}")
    print(f"Base IDs requiring translation re-review: {sorted(re_review_base_ids)}")


if __name__ == "__main__":
    main()
