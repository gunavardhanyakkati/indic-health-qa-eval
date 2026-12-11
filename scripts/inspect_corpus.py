
from pathlib import Path
import fitz
import hashlib
import csv

RAW_DIR = Path("data/raw")
OUTPUT_FILE = Path("data/corpus_inspection.csv")


def calculate_hash(file_path):
    sha = hashlib.sha256()

    with open(file_path, "rb") as file:
        for block in iter(lambda: file.read(65536), b""):
            sha.update(block)

    return sha.hexdigest()


def inspect_pdf(pdf_path):
    doc = fitz.open(pdf_path)

    metadata = doc.metadata or {}

    page_text_lengths = []
    first_page_text = ""

    for page_number, page in enumerate(doc):
        text = page.get_text("text").strip()

        page_text_lengths.append(len(text))

        if page_number == 0:
            first_page_text = text[:500]

    total_chars = sum(page_text_lengths)
    empty_pages = sum(length < 50 for length in page_text_lengths)

    result = {
        "filename": pdf_path.name,
        "relative_path": str(pdf_path),
        "title": metadata.get("title", ""),
        "author": metadata.get("author", ""),
        "pages": len(doc),
        "total_characters": total_chars,
        "pages_with_little_text": empty_pages,
        "average_chars_per_page": round(
            total_chars / len(doc), 2
        ) if len(doc) else 0,
        "sha256": calculate_hash(pdf_path),
        "first_page_preview": first_page_text.replace("\n", " ")
    }

    doc.close()

    return result


def main():
    pdf_files = list(RAW_DIR.rglob("*.pdf"))

    if not pdf_files:
        print("No PDF files found.")
        return

    results = []

    for pdf_path in pdf_files:
        try:
            result = inspect_pdf(pdf_path)
            results.append(result)

            print("\n" + "=" * 70)
            print("FILE:", result["filename"])
            print("TITLE:", result["title"])
            print("AUTHOR:", result["author"])
            print("PAGES:", result["pages"])
            print("TOTAL CHARACTERS:", result["total_characters"])
            print(
                "PAGES WITH LITTLE TEXT:",
                result["pages_with_little_text"]
            )
            print("SHA256:", result["sha256"])
            print("FIRST PAGE:")
            print(result["first_page_preview"])

        except Exception as error:
            print(f"ERROR: {pdf_path}: {error}")

    if results:
        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

        with open(
            OUTPUT_FILE,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=results[0].keys()
            )
            writer.writeheader()
            writer.writerows(results)

        print("\nInspection saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
