
import json
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/processed/cleaned_pages.jsonl"
OUTPUT = ROOT / "reports/extraction_quality_audit.txt"

def main():
    with open(INPUT, encoding="utf-8") as f:
        records = [json.loads(line) for line in f]

    documents = defaultdict(list)

    for record in records:
        if record["doc_id"] == "DOC-003":
            raw = record["cleaning_metadata"]["raw_char_count"]
            cleaned = record["cleaning_metadata"]["cleaned_char_count"]

            retention = cleaned / raw if raw else 0

            documents[record["doc_id"]].append({
                "page": record["pdf_page_number"],
                "raw": raw,
                "cleaned": cleaned,
                "retention": retention,
            })

    pages = documents["DOC-003"]

    lines = [
        "EXTRACTION QUALITY AUDIT",
        "Document: DOC-003 - Routine Immunization Manual",
        f"Total pages: {len(pages)}",
        "",
        "Pages requiring inspection (retention below 50%):",
    ]

    flagged = [p for p in pages if p["raw"] > 0 and p["retention"] < 0.50]

    for page in flagged:
        lines.append(
            f"Page {page['page']}: "
            f"{page['retention']:.1%} retained "
            f"({page['cleaned']}/{page['raw']} characters)"
        )

    lines.extend([
        "",
        f"Total flagged pages: {len(flagged)}",
        f"Pages below 10%: {sum(p['retention'] < 0.10 for p in pages if p['raw'] > 0)}",
        f"Pages below 25%: {sum(p['retention'] < 0.25 for p in pages if p['raw'] > 0)}",
        f"Pages below 50%: {len(flagged)}",
    ])

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text("\n".join(lines), encoding="utf-8")

    print("\n".join(lines))
    print(f"\nSaved audit to: {OUTPUT}")

if __name__ == "__main__":
    main()
