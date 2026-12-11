# Annotation Correction Log — Stage 2 (`indic-health-qa-eval`)

**Date:** 2026-12-11  
**Target Dataset:** `data/eval/questions.jsonl` (Pre-correction backup preserved at `data/eval/questions_v1_pre_correction.jsonl`).  
**Scope:** 20 answerable base questions (80 records) corrected. All 200 records retain `review_status: "pending_human_validation"`. Hindi, Telugu, and Hinglish translations were **not** rewritten; records whose English `question` or `gold_answer` changed are flagged with `translation_re_review_required: true`.

---

## Summary Counts
- **Total records modified:** 80 (20 base IDs × 4 languages)
- **Evidence snippets (`evidence_text`) modified:** 80 (20 base IDs × 4 languages)
- **Gold answers (`gold_answer`) modified:** 16 (4 base IDs × 4 languages: `IMM-007`, `IMM-009`, `DRTB-008`, `WHOA-002`)
- **English questions (`question`) modified:** 1 (`WHOA-002-en`)
- **Base IDs requiring translation re-review (`hi`, `te`, `hinglish`):** 4 (`IMM-007`, `IMM-009`, `DRTB-008`, `WHOA-002` — 12 translation records)

---

## Group A: Expanded Incomplete Evidence Snippets (14 Base IDs / 56 Records)

| Base ID | Source | Previous Issue | New `evidence_text` (Verbatim from `text_cleaned`) | Gold / Translation Re-review |
| :--- | :--- | :--- | :--- | :--- |
| `IMM-002` | `DOC-003` pp. 47–48 | Omitted Pentavalent vaccine and dropout children without Penta-1. | `"Zero-dose (operational & reporting purpose): Child who has not received first dose of Pentavalent vaccine by one year of age. ... All Left out/ unimmunized children of one year age are Zero Dose children ... Zero Dose children also include children, who received any other vaccines but not received Penta-1"` | Gold unchanged; no re-review needed |
| `IMM-011` | `DOC-003` p. 158 | Truncated after `"death"`; omitted hospitalization, disability, anomaly, clusters, community/parental/media concern. | `"Serious AEFI: An AEFI will be considered serious if it results in death, requires hospitalization,EVENTS results in persistent or significant disability/incapacity or congenital anomaly/birth defect or a cluster (two or more cases) of AEFIs occur in a geographical area or the AEFI evokes community concern. SERIOUS AEFIADVERSE • Death • Hospitalization • Clusters • Disability • Congenital anomaly/birth defect • Media reports/ community or parental concern"` | Gold unchanged; no re-review needed |
| `IMM-013` | `DOC-003` p. 213 | Omitted writing opening date on bottle and keeping away from direct sunlight. | `"A Vitamin A bottle, once opened, should be used within 8 weeks. Write the date of ASKED opening on the bottle. It must be kept away from direct sunlight."` | Gold unchanged; no re-review needed |
| `DRTB-004` | `DOC-001` p. 32 | Only quoted age < 14 years; omitted resistance, LFT, extrapulmonary, cardiac, and QTcF criteria. | `"i. Person with age below 14 years ii. Person with documented resistance to Bdq, Lzd and/ or Pa. iii. Person with significant liver dysfunction [LFT (Liver enzymes and/ or total bilirubin); AST/ALT>3.0 x ULN and Total Bilirubin >2.0 x ULN] iv. People with severe forms of extrapulmonary-MDR-TB like CNS TB, spinal/ skeletal TB, or disseminated TB (miliary TB or TB with multiorgan involvement) v. Person with significant Cardiac conduction abnormalities in the heart- including structural heart disease, syncope, long QT syndrome, AV blocks, Reentry arrhythmias etc. ... Baseline QTcF is >450 ms in males & QTcF is >470 ms in females in baseline ECG"` | Gold unchanged; no re-review needed |
| `DRTB-006` | `DOC-001` p. 38 | Omitted bullet `c.` (monthly clinical, smear, and culture follow-up). | `"b. In case of grade 3-4 intolerance to Mfx, drop Mfx, complete the rest of the regimen as BPaL and extend the treatment up to 39 weeks. c. Extension of treatment upto 39 weeks should be done with strict clinical evaluation and smear and culture microbiological follow-up at monthly interval."` | Gold unchanged; no re-review needed |
| `DRTB-009` | `DOC-001` p. 60 | Only quoted bullet `i.` (`month 04` culture). | `"Failure outcome definitions for BPaLM: Failure will include i. The culture of sample collected at month 04 or later is positive for M.TB. ii. Amplification of resistance to B, Pa and or L iii. No clinical response iv. Discontinuation of B, Pa or Lzd because of intolerance, toxicity at any point of time v. In case of treatment interruptions, if after resuming the treatment may not be completed within 4 weeks of extension i.e., within 30 weeks or 43 weeks"` | Gold unchanged; no re-review needed |
| `DRTB-010` | `DOC-001` p. 70 | Only quoted first peripheral neuropathy bullet. | `"Symptoms/ signs of neuropathy: ●● Numbness, Burning, prickly (pins and needles) feelings in the feet ●● Feel hurt when bed covers touch the skin. ●● Inability to distinguish hot or cold water while bathing ●● Slipping off the footwear without knowledge ●● Inability to place his soles on the ground. ●● Frequent sores or ulcers on the feet. ●● Worsening of symptoms at night or increase in leg pain while walking"` | Gold unchanged; no re-review needed |
| `AMB-002` | `DOC-002` p. 47 *(unverified provenance)* | Omitted `20 mg elemental Iron + 100 mcg` folic acid. | `"Biweekly, 1 ml Iron and Folic Acid syrup ... (Each ml contains 20 mg elemental Iron + 100 ... mcg)"` | Gold unchanged; no re-review needed |
| `AMB-003` | `DOC-002` p. 48 *(unverified provenance)* | Omitted `45mg elemental Iron + 400 mcg Folic Acid`. | `"Weekly, one Pink WIFS-IFA tablet ... (Each sugar coated tablet contains 45mg ... elemental Iron + 400 mcg Folic Acid)"` | Gold unchanged; no re-review needed |
| `AMB-004` | `DOC-002` p. 48 *(unverified provenance)* | Omitted `60 mg elemental Iron + 500 mcg Folic Acid`. | `"Weekly, one Blue WIFS-IFA tablet ... (Each sugar coated tablet contains 60 mg ... elemental Iron + 500 mcg Folic Acid )"` | Gold unchanged; no re-review needed |
| `AMB-005` | `DOC-002` p. 50 *(unverified provenance)* | Omitted second trimester and `60 mg elemental Iron + 500 mcg Folic Acid`. | `"Daily one Red-IFA tablet for 180 days starting ... from the second trimester of pregnancy. ... (Each sugar coated tablet contains 60 mg ... elemental Iron + 500 mcg Folic Acid )"` | Gold unchanged; no re-review needed |
| `AMB-007` | `DOC-002` p. 55 *(unverified provenance)* | Omitted `Severe < 8.0 g/dl` in Adult males table. | `"Age 15 years & above ... Non anemic 13.0 g/dL or higher ... Severe < 8.0 g/dl"` | Gold unchanged; no re-review needed |
| `AMB-010` | `DOC-002` p. 105 *(unverified provenance)* | Only quoted stage 1 (`Awareness`). | `"Awareness – Understanding anemia, Hb levels, and its impact‣ Initial Action – Improved diet and uptake of IFA supplementation‣ Habit Formation – Regular practice supported by family/community through repeated‣ nudges Sustained Behaviour – Long-term adherence through continued engagement‣"` | Gold unchanged; no re-review needed |
| `WHOT-002` | `DOC-005` p. 2 | Only quoted `"diabetes (high blood sugar)"`. | `"Certain conditions can increase a person’s risk for TB disease: diabetes (high blood sugar) weakened immune system (for example, from HIV) undernutrition tobacco use Regions English harmful use of alcohol."` | Gold unchanged; no re-review needed |

---

## Group B: Substantive Mismatches Corrected (6 Base IDs / 24 Records)

1. **`IMM-004`** (`DOC-003`, p. 112)
   - **Previous Issue:** Quoted salt/sub-zero warning in Table 6.3 instead of icepack conditioning paragraph.
   - **New `evidence_text`:** `"Conditioning of frozen Icepacks: Icepacks come out of the freezer at a temperature of about -20°C. They need to be kept at room temperature for a period of time to allow the ice at the core of the icepack to rise to 0°C. ... Conditioning of icepacks prevents freezing of vaccines during transport"`
   - **Gold / Translation:** `gold_answer` unchanged; no translation re-review required.

2. **`IMM-005`** (`DOC-003`, p. 115)
   - **Previous Issue:** Omitted twice-daily temperature recording sentence.
   - **New `evidence_text`:** `"Temperature recording from the CCE should be entered twice daily (including Sundays and holidays) by the cold-chain handler in the Temperature logbook (Fig 6.12)."`
   - **Gold / Translation:** `gold_answer` unchanged; no translation re-review required.

3. **`IMM-007`** (`DOC-003`, p. 47)
   - **Previous Issue:** Question compares `Complete Immunization` vs. `FIC plus` by age, but `gold_answer` and `evidence_text` omitted `FIC plus` (`by one year of age`).
   - **New `evidence_text`:** `"FIC plus: Child who has received all the vaccines given in the Universal Immunization Programme (UIP) by one year of age. Complete Immunization: Child who has received all the vaccines given in the Universal Immunization Programme (UIP) by two years of age."`
   - **New `gold_answer`:** `"FIC plus refers to a child who has received all vaccines given in the Universal Immunization Programme (UIP) by one year of age, whereas Complete Immunization refers to a child who has received all UIP vaccines by two years of age."`
   - **Translation Re-review:** `IMM-007-hi`, `IMM-007-te`, `IMM-007-hinglish` flagged (`translation_re_review_required: true`).

4. **`IMM-009`** (`DOC-003`, p. 52)
   - **Previous Issue:** `gold_answer` was phrased as a prevention-method sentence instead of directly answering `"Within 24 hours of birth"`.
   - **New `evidence_text`:** `"By vaccinating children with Hepatitis B vaccine birth dose within 24 hrs of birth and completing the Pentavalent vaccine (which also contains Hep B vaccine) dose schedule as per the immunization schedule."`
   - **New `gold_answer`:** `"Within 24 hours of birth (followed by completing the Pentavalent vaccine dose schedule as per the immunization schedule)."`
   - **Translation Re-review:** `IMM-009-hi`, `IMM-009-te`, `IMM-009-hinglish` flagged (`translation_re_review_required: true`).

5. **`DRTB-008`** (`DOC-001`, p. 50)
   - **Previous Issue:** Blanket `"No"` omitted the conditional `<20 or <24 weeks` MTP exception and fallback regimens on p. 50.
   - **New `evidence_text`:** `"Pa is not recommended during the lactating period unless the mother is willing to replace breastfeeding with formula feed. Thus, the recommendation of the BPaLM regimen doesn’t apply to pregnant and breastfeeding women. ... 1. BPaLM regimen may be considered if the pregnant women with <20 or <24 weeks gestation and who is willing for medical termination of pregnancy (as per latest MTP gazette notification) ... If she is unwilling for MTP or has a pregnancy > 24 weeks duration, she needs to be treated with or shifted from BPaLM (if already initiated), based on eligibility and in the given order of preference, to 9-11 month shorter oral MDR/ RR-TB regimen or longer oral M/XDR-TB regimen."`
   - **New `gold_answer`:** `"In general, the BPaLM regimen recommendation does not apply to pregnant and breastfeeding women, and pretomanid (Pa) is not recommended during lactation unless the mother is willing to replace breastfeeding with formula feed. However, BPaLM may be considered in pregnant women at <20 or <24 weeks gestation who are willing to undergo medical termination of pregnancy (MTP) as per the latest MTP gazette notification / MTP (Amendment) Act, 2021; otherwise, or after 24 weeks gestation, a 9–11 month shorter oral or 18–20 month longer oral regimen should be used in consultation with an obstetrician."`
   - **Translation Re-review:** `DRTB-008-hi`, `DRTB-008-te`, `DRTB-008-hinglish` flagged (`translation_re_review_required: true`).

6. **`WHOA-002`** (`DOC-004`, pp. 2–3)
   - **Previous Issue:** Question asked for *"common signs and symptoms"* while `gold_answer` mixed overview and *severe* anaemia symptoms and omitted common symptoms on p. 2.
   - **New `en` Question (`WHOA-002-en`):** `"What signs and symptoms of anaemia (including common/non-specific symptoms and severe anaemia symptoms) are listed in the WHO fact sheet?"`
   - **New `evidence_text`:** `"Anaemia causes symptoms such as fatigue, reduced physical work capacity, and shortness of breath. ... Common and non-specific symptoms of anaemia include: tiredness dizziness or feeling light-headed cold hands and feet headache shortness of breath, especially upon exertion. Severe anaemia can cause more serious symptoms including: pale mucous membranes (in the mouth, nose etc.) ... pale skin and under the fingernails rapid breathing and heart rate dizziness when standing up bruising more easily."`
   - **New `gold_answer`:** `"Overview symptoms include fatigue, reduced physical work capacity, and shortness of breath. Common and non-specific symptoms include tiredness, dizziness or feeling light-headed, cold hands and feet, headache, and shortness of breath (especially upon exertion). Severe anaemia symptoms include pale mucous membranes (in the mouth, nose, etc.), pale skin and under the fingernails, rapid breathing and heart rate, dizziness when standing up, and bruising more easily."`
   - **Translation Re-review:** `WHOA-002-hi`, `WHOA-002-te`, `WHOA-002-hinglish` flagged (`translation_re_review_required: true`).
