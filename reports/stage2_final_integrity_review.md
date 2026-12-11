# Stage 2.1 — Final Annotation Integrity Review

**Review Date:** 2026-12-11  
**Scope:** Verification of Stage 2 corrections (`data/eval/questions.jsonl`) without modifying `questions.jsonl`, translations, gold answers, or benchmark outputs.

---

## 1. Structural, Flag, Backup & Benchmark Integrity
- **Record & Group Counts:** `200` records across `50` unique `base_id`s, each with all 4 language variants (`en`, `hi`, `te`, `hinglish`) and identical shared fields (`doc_id`, `topic`, `evidence_pages`, `evidence_text`, `gold_answer`, `answerable`).
- **Pending Status:** All `200` records remain `review_status: "pending_human_validation"`.
- **Translation Re-review Flags:** All `12` expected translation records (`IMM-007`, `IMM-009`, `DRTB-008`, `WHOA-002` × `hi`/`te`/`hinglish`) carry `translation_re_review_required: true`.
- **Backup Integrity:** `data/eval/questions_v1_pre_correction.jsonl` is byte-for-byte identical (line-ending normalized) to `git show HEAD:data/eval/questions.jsonl`.
- **Benchmark Integrity:** `experiments/results/` (v1) and `experiments/results_v2/` (v2) were not modified during Stage 2 or Stage 2.1.

---

## 2. Evidence-Text Integrity Findings
Inspection of all 80 modified `evidence_text` values against `text_cleaned` in `data/processed/quality_checked_pages.jsonl` confirms every segment is traceable to its cited page(s), **with the following non-trivial caveats**:
1. **Multi-segment excerpts (`...`)**: 10 base IDs (`IMM-002`, `IMM-004`, `DRTB-004`, `DRTB-008`, `AMB-002`, `AMB-003`, `AMB-004`, `AMB-005`, `AMB-007`, `WHOA-002`) join non-adjacent `text_cleaned` segments using `" ... "` and should be described as multi-segment excerpts rather than single contiguous verbatim quotes.
2. **Preserved PDF extraction contamination**:
   - `IMM-011` (`DOC-003` p. 158): inline sidebar headers (`hospitalization,EVENTS results`, `SERIOUS AEFIADVERSE`).
   - `IMM-013` (`DOC-003` p. 213): inline sidebar word (`Write the date of ASKED opening on the bottle.`).
   - `DRTB-010` (`DOC-001` p. 70): raw `●●` bullet glyphs.
   - `WHOT-002` (`DOC-005` p. 2): inline web navigation text (`Regions English`).
   - `AMB-002`, `AMB-003`, `AMB-004`, `AMB-005`, `AMB-010` (`DOC-002` pp. 47, 48, 50, 105): two-column table interleaving and mid-phrase `‣` bullet glyph, compounded by `DOC-002`'s unverified Studocu provenance.

---

## 3. `DRTB-008` (`DOC-001` p. 50) Source-Page Verification
Re-opening the full `text_cleaned` of `DOC-001` p. 50 confirms:
- **Lactation:** `"Pa is not recommended during the lactating period unless the mother is willing to replace breastfeeding with formula feed. Thus, the recommendation of the BPaLM regimen doesn’t apply to pregnant and breastfeeding women."` (And later: `"Lactating mother should be encouraged for breastfeeding, if she is smear/ culture negative and not on Pa containing regimen."`)
- **Pregnancy / MTP exception (ambiguous source wording preserved):** Item 1 states `"BPaLM regimen may be considered if the pregnant women with <20 or <24 weeks gestation and who is willing for medical termination of pregnancy (as per latest MTP gazette notification)"`, while a later bullet states `"If the pregnancy is < 24 weeks, the decision to continue the BPaLM regimen would depend upon the willingness of the patient to opt for an MTP as per MTP (amendment) act, 2021."` We do **not** infer why both `<20` and `<24` appear; this ambiguity is flagged for human clinical review.
- **Alternative regimens & obstetrician consultation:** Page 50 states `"It is prudent to solicit the opinion of an obstetrician while treating such patients"` and `"must be evaluated in consultation with an obstetrician"`, and recommends shifting to `"9-11 month shorter oral MDR/ RR-TB regimen or longer oral M/XDR-TB regimen"` if unwilling for MTP or `> 24 weeks`. Note that the `"in consultation with an obstetrician"` clause in `gold_answer` is supported by p. 50 overall, though it sits outside `DRTB-008`'s current `evidence_text` excerpt; flagged for human review.

---

## 4. IDs Requiring Original-PDF Visual Inspection
- **Extraction/Layout Artifacts:** `IMM-011`, `IMM-013`, `DRTB-010`, `WHOT-002`
- **Clinical / Source Ambiguity:** `DRTB-008`
- **Table Interleaving + Unverified Studocu Provenance (`DOC-002`):** `AMB-001`, `AMB-002`, `AMB-003`, `AMB-004`, `AMB-005`, `AMB-006`, `AMB-007`, `AMB-008`, `AMB-009`, `AMB-010`
