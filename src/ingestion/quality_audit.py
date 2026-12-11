
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = ROOT / "data/processed/cleaned_pages.jsonl"
OUTPUT_FILE = ROOT / "data/processed/quality_checked_pages.jsonl"


def classify_page(record):
    metadata = record["cleaning_metadata"]

    raw = metadata["raw_char_count"]
    cleaned = metadata["cleaned_char_count"]

    retention = cleaned / raw if raw else 0.0

    if cleaned == 0:
        status = "empty"
    elif retention < 0.10:
        status = "critical_review"
    elif retention < 0.50:
        status = "manual_review"
    else:
        status = "acceptable_pending_validation"

    record["quality_metadata"] = {
        "retention_ratio": round(retention, 4),
        "quality_status": status,
        "requires_manual_review": status in [
            "critical_review",
            "manual_review",
        ],
    }

    return record


def main():
    with open(INPUT_FILE, encoding="utf-8") as f:
        records = [json.loads(line) for line in f]

    checked = [classify_page(record) for record in records]

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for record in checked:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    counts = {}

    for record in checked:
        status = record["quality_metadata"]["quality_status"]
        counts[status] = counts.get(status, 0) + 1

    print("Quality classification complete.")
    print("Total pages:", len(checked))
    print("Classification:", counts)
    print("Saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
