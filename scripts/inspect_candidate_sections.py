
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/processed/quality_checked_pages.jsonl"

# PDF page numbers are one-indexed.
RANGES = [
    (41, 48),
    (51, 56),
    (107, 123),
    (157, 167),
    (213, 221),
]

def main():
    with open(INPUT, encoding="utf-8") as f:
        records = [json.loads(line) for line in f]

    selected = [
        r for r in records
        if r["doc_id"] == "DOC-003"
        and any(start <= r["pdf_page_number"] <= end
                for start, end in RANGES)
    ]

    output = ROOT / "reports/candidate_immunization_sections.txt"

    with open(output, "w", encoding="utf-8") as f:
        for record in selected:
            f.write(
                f"\n{'=' * 70}\n"
                f"DOC-003 | PDF PAGE {record['pdf_page_number']}\n"
                f"Quality: "
                f"{record['quality_metadata']['quality_status']}\n"
                f"{'=' * 70}\n"
            )
            f.write(record["text_cleaned"] + "\n")

    print("Pages extracted:", len(selected))
    print("Saved to:", output)

if __name__ == "__main__":
    main()
