
import json
import re
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/processed/quality_checked_pages.jsonl"

def main():
    documents = defaultdict(list)

    with open(INPUT, encoding="utf-8") as f:
        for line in f:
            record = json.loads(line)

            if record["quality_metadata"]["quality_status"] in (
                "empty",
                "critical_review",
            ):
                continue

            text = record["text_cleaned"]

            for line_text in text.splitlines():
                line_text = line_text.strip()

                if not line_text or len(line_text) > 110:
                    continue

                # Candidate headings: numbered sections or short
                # standalone lines with substantial alphabetic content.
                numbered = re.match(
                    r"^(\d+(\.\d+)*|chapter\s+\d+|annexure\s+\d+)",
                    line_text,
                    re.IGNORECASE,
                )

                words = line_text.split()
                mostly_uppercase = (
                    len(words) >= 2
                    and sum(c.isupper() for c in line_text if c.isalpha())
                    / max(1, sum(c.isalpha() for c in line_text))
                    > 0.75
                )

                if numbered or mostly_uppercase:
                    documents[record["doc_id"]].append(
                        (record["pdf_page_number"], line_text)
                    )

    for doc_id, headings in sorted(documents.items()):
        print(f"\n{'=' * 65}")
        print(doc_id)
        print("=" * 65)

        seen = set()
        for page, heading in headings:
            key = (page, heading)
            if key not in seen:
                print(f"Page {page}: {heading}")
                seen.add(key)

if __name__ == "__main__":
    main()
