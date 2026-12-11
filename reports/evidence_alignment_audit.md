# Evidence Alignment Audit — `indic-health-qa-eval`

**Last Updated:** 2026-12-11 (Stage 2.1 Final Integrity Review)  
**Dataset:** `data/eval/questions.jsonl` (50 base questions / 200 records) vs. `data/processed/quality_checked_pages.jsonl` (512 pages).  
**Pre-Correction Backup:** `data/eval/questions_v1_pre_correction.jsonl` (verified identical to `git HEAD`).

> [!WARNING]
> **Provenance & Validation Caveats:**
> - `DOC-002` (*Anemia Mukt Bharat Abhiyaan Operational Guidelines*, June 2026 candidate) was sourced from a Studocu-labelled PDF and remains **unverified** against an official government source.
> - Page quality `acceptable_pending_validation` indicates automated extraction retention only; it does **not** mean the source text or gold annotations have been human-validated against the original PDFs.
> - **Corrected annotations are NOT human-validated:** All 200 records remain `review_status: "pending_human_validation"`.

---

## 1. Current Post-Correction Classification (Stage 2 / 2.1)

| Current Status | Base IDs | Records | Notes |
| :--- | :---: | :---: | :--- |
| **`fully_supported_by_evidence_text` (pending human validation)** | **44** | **176** | `evidence_text` directly supports every material claim in `gold_answer` (includes 10 base IDs using `...` to join non-adjacent `text_cleaned` segments, and items with minor PDF extraction artifacts flagged in Section 3). |
| **Flagged for clinical / source-PDF nuance review** | **1** | **4** | `DRTB-008` (`DOC-001` p. 50): source text itself contains ambiguous `"<20 or <24 weeks"` wording, and `"in consultation with an obstetrician"` in `gold_answer` appears elsewhere on p. 50 outside the current `evidence_text` excerpt. |
| **`partially_supported_evidence_snippet_incomplete`** | **0** | **0** | All 14 historical items were expanded in Stage 2 (`reports/annotation_correction_log.md`). |
| **`unsupported_or_misaligned`** | **0** | **0** | All 6 historical mismatches were addressed in Stage 2 (with `DRTB-008` retained above for human clinical review). |
| **Unanswerable / Adversarial (Verified)** | **5** | **20** | `UNA-001` (`out_of_scope`), `UNA-002` (`adversarial_dosage`), `UNA-003` (`out_of_scope`), `UNA-004` (`ambiguous`), `UNA-005` (`false_premise`). |
| **Total** | **50** | **200** | **12** translation records (`IMM-007`, `IMM-009`, `DRTB-008`, `WHOA-002` × `hi`/`te`/`hinglish`) carry `translation_re_review_required: true`. |

### Current Base IDs by Status
- **Aligned & Supported (`text_cleaned` level, pending human PDF validation — 44 base IDs):**
  - `IMM-001`–`IMM-015` (15), `DRTB-001`–`DRTB-007`, `DRTB-009`, `DRTB-010` (9), `AMB-001`–`AMB-010` (10, subject to `DOC-002` provenance caveat), `WHOA-001`–`WHOA-005` (5), `WHOT-001`–`WHOT-005` (5).
- **Flagged for Clinical / Source-PDF Nuance Review (1 base ID):** `DRTB-008`.
- **Unanswerable / Adversarial (5 base IDs):** `UNA-001`–`UNA-005`.

---

## 2. Extraction Integrity & Original-PDF Visual Inspection Flags

Several Stage 2 `evidence_text` values preserve raw `text_cleaned` extraction artifacts or use `" ... "` to join non-adjacent segments on the same page. They must **not** be treated as clean, contiguous verbatim quotes without original-PDF visual inspection:
- **Multi-segment `" ... "` excerpts (10 base IDs / 40 records):** `IMM-002`, `IMM-004`, `DRTB-004`, `DRTB-008`, `AMB-002`, `AMB-003`, `AMB-004`, `AMB-005`, `AMB-007`, `WHOA-002`.
- **PDF layout / sidebar / bullet extraction contamination (9 base IDs + all `DOC-002`):**
  - `IMM-011` (`DOC-003` p. 158): sidebar headers merged inline (`hospitalization,EVENTS results`, `SERIOUS AEFIADVERSE`).
  - `IMM-013` (`DOC-003` p. 213): sidebar header merged mid-sentence (`Write the date of ASKED opening on the bottle.`).
  - `DRTB-010` (`DOC-001` p. 70): raw `●●` PDF bullet glyphs preserved.
  - `WHOT-002` (`DOC-005` p. 2): web-menu text merged inline (`tobacco use Regions English harmful use of alcohol.`).
  - `AMB-002`, `AMB-003`, `AMB-004`, `AMB-005` (`DOC-002` pp. 47, 48, 50): two-column table interleaving split dosages across `"Platforms"` text; `AMB-010` (`DOC-002` p. 105) has mid-phrase `‣` glyph (`repeated‣ nudges`). All `AMB-001`–`AMB-010` require official-source verification due to Studocu provenance.

---

## 3. Historical Pre-Correction Audit Summary (Stage 1 — Archived)

*Preserved for audit traceability. All 20 items below were modified in Stage 2 (`reports/annotation_correction_log.md`); see Section 1 for current counts.*

- **Historical `fully_supported_by_evidence_text` (25 base IDs / 100 records):** `IMM-001`, `IMM-003`, `IMM-006`, `IMM-008`, `IMM-010`, `IMM-012`, `IMM-014`, `IMM-015`, `DRTB-001`, `DRTB-002`, `DRTB-003`, `DRTB-005`, `DRTB-007`, `AMB-001`, `AMB-006`, `AMB-008`, `AMB-009`, `WHOA-001`, `WHOA-003`, `WHOA-004`, `WHOA-005`, `WHOT-001`, `WHOT-003`, `WHOT-004`, `WHOT-005`.
- **Historical `partially_supported_evidence_snippet_incomplete` (14 base IDs / 56 records — resolved in Stage 2):** `IMM-002`, `IMM-011`, `IMM-013`, `DRTB-004`, `DRTB-006`, `DRTB-009`, `DRTB-010`, `AMB-002`, `AMB-003`, `AMB-004`, `AMB-005`, `AMB-007`, `AMB-010`, `WHOT-002`.
- **Historical `unsupported_or_misaligned` (6 base IDs / 24 records — addressed in Stage 2):** `IMM-004`, `IMM-005`, `IMM-007`, `IMM-009`, `DRTB-008`, `WHOA-002`.
