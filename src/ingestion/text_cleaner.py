
import json
import logging
import re
import unicodedata

from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    ROOT_DIR / "data" / "processed" / "extracted_pages.jsonl"
)

OUTPUT_FILE = (
    ROOT_DIR / "data" / "processed" / "cleaned_pages.jsonl"
)

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s"
)

logger = logging.getLogger(__name__)


def normalize_unicode(text):
    """
    Normalize Unicode representations while preserving
    the original meaning of extracted text.
    """

    # Canonical Unicode normalization.
    text = unicodedata.normalize("NFC", text)

    # Normalize different line-ending conventions.
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Replace non-breaking spaces with regular spaces.
    text = text.replace("\u00a0", " ")

    # Remove soft hyphen formatting characters.
    text = text.replace("\u00ad", "")

    return text


def remove_control_characters(text):
    """
    Remove unwanted control characters while preserving
    newlines and tabs.
    """

    cleaned = []

    for char in text:
        if char in ("\n", "\t"):
            cleaned.append(char)

        elif unicodedata.category(char) == "Cc":
            continue

        else:
            cleaned.append(char)

    return "".join(cleaned)


def normalize_whitespace(text):
    """
    Normalize spacing without destroying paragraph structure.
    """

    # Remove leading/trailing spaces from individual lines.
    lines = [
        line.strip()
        for line in text.split("\n")
    ]

    # Collapse repeated horizontal whitespace.
    lines = [
        re.sub(r"[ \t]+", " ", line)
        for line in lines
    ]

    text = "\n".join(lines)

    # Preserve paragraph separation but remove excessive
    # consecutive blank lines.
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def clean_text(raw_text):
    """
    Apply conservative text cleaning.
    """

    if not raw_text:
        return ""

    text = normalize_unicode(raw_text)

    text = remove_control_characters(text)

    text = normalize_whitespace(text)

    return text


def process_record(record):
    """
    Add cleaned text without modifying the original text.
    """

    raw_text = record.get("text_raw", "")

    cleaned_text = clean_text(raw_text)

    # Preserve all original metadata and raw text.
    processed_record = record.copy()

    processed_record["text_cleaned"] = cleaned_text

    processed_record["cleaning_metadata"] = {
        "raw_char_count": len(raw_text),
        "cleaned_char_count": len(cleaned_text),
        "characters_removed": len(raw_text) - len(cleaned_text),
        "is_cleaned_empty": len(cleaned_text) == 0
    }

    return processed_record


def load_jsonl(file_path):
    records = []

    with open(
        file_path,
        "r",
        encoding="utf-8"
    ) as file:

        for line in file:
            if line.strip():
                records.append(json.loads(line))

    return records


def save_jsonl(records, file_path):
    file_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        file_path,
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


def main():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    logger.info("Loading extracted pages...")

    records = load_jsonl(INPUT_FILE)

    logger.info(
        "Loaded %d page records",
        len(records)
    )

    cleaned_records = [
        process_record(record)
        for record in records
    ]

    save_jsonl(
        cleaned_records,
        OUTPUT_FILE
    )

    empty_pages = sum(
        record["cleaning_metadata"]["is_cleaned_empty"]
        for record in cleaned_records
    )

    logger.info(
        "Processed %d pages",
        len(cleaned_records)
    )

    logger.info(
        "Pages with no cleaned text: %d",
        empty_pages
    )

    logger.info(
        "Output saved to: %s",
        OUTPUT_FILE
    )


if __name__ == "__main__":
    main()
