# Human Validation Status Report — `indic-health-qa-eval`

> [!WARNING]
> - All records in `data/eval/questions.jsonl` retain `review_status: "pending_human_validation"`.
> - `DOC-002` (*Anemia Mukt Bharat Abhiyaan Operational Guidelines*, June 2026 candidate) was sourced from a Studocu-labelled PDF and remains **unverified** against an official government source.
> - This benchmark is for research evaluation only and is **not** clinically validated.

## 1. Overall Coverage
- **Total base questions:** 50 (200 language records)
- **Base questions reviewed (English):** 50
- **Base questions awaiting English review:** 0
- **Total language records not yet reviewed:** 150 / 200
- **Reviewer disagreements:** 2 (unresolved: 0)

## 2. Per-Language Coverage
| Language | Total | Reviewed | Approved | Needs Revision | Uncertain | Independently Verified (>=2 reviewers) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `en` | 50 | 50 | 36 | 0 | 14 | 0 |
| `hi` | 50 | 0 | 0 | 0 | 0 | 0 |
| `te` | 50 | 0 | 0 | 0 | 0 | 0 |
| `hinglish` | 50 | 0 | 0 | 0 | 0 | 0 |

## 3. IDs Awaiting Original-PDF Visual Inspection
`IMM-011`, `IMM-013`, `DRTB-008`, `DRTB-010`, `WHOT-002`, `AMB-001`, `AMB-002`, `AMB-003`, `AMB-004`, `AMB-005`, `AMB-006`, `AMB-007`, `AMB-008`, `AMB-009`, `AMB-010`

## 4. IDs Requiring Translation Re-Review / Correction
`IMM-007-hi`, `IMM-007-te`, `IMM-007-hinglish`, `IMM-009-hi`, `IMM-009-te`, `IMM-009-hinglish`, `DRTB-008-hi`, `DRTB-008-te`, `DRTB-008-hinglish`, `WHOA-002-hi`, `WHOA-002-te`, `WHOA-002-hinglish`

## 5. Reviewer Disagreements
- `DRTB-010-en`: decisions=['approved', 'uncertain'], reviewers=['Gunavardhan'], resolved=True
- `WHOA-002-en`: decisions=['approved', 'uncertain'], reviewers=['Gunavardhan'], resolved=True
