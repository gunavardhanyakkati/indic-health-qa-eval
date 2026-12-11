
import json
import logging
from pathlib import Path

import pymupdf
import yaml


# Project root
ROOT_DIR = Path(__file__).resolve().parents[2]

CONFIG_PATH = ROOT_DIR / "configs" / "corpus.yaml"
OUTPUT_DIR = ROOT_DIR / "data" / "processed"

OUTPUT_FILE = OUTPUT_DIR / "extracted_pages.jsonl"

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s"
)

logger = logging.getLogger(__name__)


def load_corpus_config():
    """Load the document registry."""

    with open(CONFIG_PATH, "r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    return config["documents"]


def extract_pdf_pages(document):
    """
    Extract text page by page while preserving
    document and page-level metadata.
    """

    pdf_path = ROOT_DIR / document["path"]

    if not pdf_path.exists():
        raise FileNotFoundError(
            f"PDF not found: {pdf_path}"
        )

    records = []

    pdf = pymupdf.open(pdf_path)

    try:
        pdf_metadata = pdf.metadata or {}

        logger.info(
            "Processing %s (%d pages)",
            document["doc_id"],
            len(pdf)
        )

        for page_index, page in enumerate(pdf):

            # Preserve original extracted text.
            raw_text = page.get_text(
                "text",
                sort=True
            )

            record = {
                "doc_id": document["doc_id"],
                "title": document["title"],
                "organization": document["organization"],
                "topic": document["topic"],
                "version": str(document["version"]),
                "source_file": document["path"],

                # PDF page index is zero-based.
                "pdf_page_index": page_index,

                # Human-readable page number is one-based.
                "pdf_page_number": page_index + 1,

                "text_raw": raw_text,

                "char_count": len(raw_text),

                "is_empty": len(raw_text.strip()) == 0,

                "pdf_metadata": {
                    "title": pdf_metadata.get("title"),
                    "author": pdf_metadata.get("author"),
                    "creation_date": pdf_metadata.get(
                        "creationDate"
                    )
                }
            }

            records.append(record)

    finally:
        pdf.close()

    return records


def save_records(records):
    """Save extracted pages in JSONL format."""

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        for record in records:
            file.write(
                json.dumps(
                    record,
                    ensure_ascii=False
                ) + "\n"
            )

    logger.info(
        "Saved %d pages to %s",
        len(records),
        OUTPUT_FILE
    )


def main():

    documents = load_corpus_config()

    active_documents = [
        document
        for document in documents
        if document.get("active", False)
    ]

    logger.info(
        "Active documents: %d",
        len(active_documents)
    )

    all_records = []

    for document in active_documents:

        try:
            records = extract_pdf_pages(document)

            all_records.extend(records)

            logger.info(
                "%s: extracted %d pages",
                document["doc_id"],
                len(records)
            )

        except Exception:
            logger.exception(
                "Failed to process %s",
                document["doc_id"]
            )
            raise

    save_records(all_records)


if __name__ == "__main__":
    main()
