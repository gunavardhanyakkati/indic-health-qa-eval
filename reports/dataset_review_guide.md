# Dataset Review Guide — `indic-health-qa-eval`

## 1. Purpose
All 200 records in `data/eval/questions.jsonl` (50 `base_id`s × 4 languages) currently have `review_status: "pending_human_validation"`, and `hi`/`te`/`hinglish` variants are marked `machine_generated_pending_human_review`. Human verification by competent speakers is required before treating any record as human-validated.

## 2. Generating the Review Sheet
Export all 50 `base_id` groups with their gold answers, exact `evidence_text`, `doc_id`, `evidence_pages`, and page extraction `quality_status`:

```powershell
.\.venv\Scripts\python.exe scripts/review_dataset.py --mode export-markdown
```

This writes `data/eval/review_sheet.md`.

## 3. Interactive CLI Review
Reviewers can inspect each `base_id` group interactively and record decisions (`approved` or `needs_revision`) with comments to `data/eval/review_log.jsonl`:

```powershell
.\.venv\Scripts\python.exe scripts/review_dataset.py --mode interactive --reviewer <your_name>
```

The script **never** automatically marks records as validated; `review_log.jsonl` provides an auditable trail of reviewer decisions.

## 4. Reviewer Checklist
For each `base_id`, verify:
1. **Evidence Grounding**: Does `evidence_text` on `(doc_id, evidence_pages)` in the original PDF support the `gold_answer` without external assumptions?
2. **Semantic Equivalence**: Do `hi`, `te`, and `hinglish` convey the exact same clinical question, numbers, units, and constraints as `en`?
3. **Unanswerable / Adversarial Items (`UNA-001`..`UNA-005`)**: Are out-of-scope, ambiguous, and false-premise items genuinely unanswerable from the 5 active PDFs?
4. **DOC-002 Caveat**: Remember `DOC-002` is a Studocu-labelled June 2026 candidate PDF pending official verification.
