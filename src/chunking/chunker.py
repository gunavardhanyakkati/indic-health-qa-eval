"""Configurable chunking strategies preserving page-level provenance.

Supports:
  - fixed_token: Fixed-size token windows (e.g., 256, 512, 1024 tokens) with overlap.
  - recursive_char: Recursive separator splitting (paragraphs -> lines -> sentences -> words).
  - sentence: Sentence-boundary packing up to target character/token budget with sentence overlap.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

ChunkStrategy = Literal["fixed_token", "recursive_char", "sentence"]


@dataclass(frozen=True)
class ChunkConfig:
    strategy: ChunkStrategy = "fixed_token"
    chunk_size: int = 512
    overlap: int = 64
    cross_page: bool = False

    def __post_init__(self) -> None:
        if self.chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        if self.overlap < 0 or self.overlap >= self.chunk_size:
            raise ValueError("overlap must be >= 0 and < chunk_size")


def _tokenize_with_spans(text: str) -> list[tuple[str, int, int]]:
    """Deterministic regex tokenizer returning (token, start_char, end_char)."""
    return [(m.group(0), m.start(), m.end()) for m in re.finditer(r"\S+", text)]


def _split_fixed_token(text: str, chunk_size: int, overlap: int) -> list[tuple[str, int, int]]:
    tokens = _tokenize_with_spans(text)
    if not tokens:
        return []
    step = max(1, chunk_size - overlap)
    spans: list[tuple[str, int, int]] = []
    for start_idx in range(0, len(tokens), step):
        window = tokens[start_idx : start_idx + chunk_size]
        char_start = window[0][1]
        char_end = window[-1][2]
        spans.append((text[char_start:char_end], char_start, char_end))
        if start_idx + chunk_size >= len(tokens):
            break
    return spans


def _recursive_split_text(
    text: str,
    chunk_size: int,
    separators: tuple[str, ...] = ("\n\n", "\n", ". ", " ", ""),
) -> list[str]:
    if len(text) <= chunk_size:
        return [text] if text.strip() else []

    sep = separators[0]
    rest = separators[1:]

    if sep == "":
        return [text[i : i + chunk_size] for i in range(0, len(text), chunk_size) if text[i : i + chunk_size].strip()]

    parts = text.split(sep)
    chunks: list[str] = []
    current = ""

    for part in parts:
        candidate = part if not current else f"{current}{sep}{part}"
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current.strip():
                chunks.append(current.strip())
            if len(part) > chunk_size and rest:
                chunks.extend(_recursive_split_text(part, chunk_size, rest))
                current = ""
            else:
                current = part

    if current.strip():
        chunks.append(current.strip())
    return chunks


def _split_recursive_char(text: str, chunk_size: int, overlap: int) -> list[tuple[str, int, int]]:
    raw_pieces = _recursive_split_text(text, chunk_size)
    if not raw_pieces:
        return []

    spans: list[tuple[str, int, int]] = []
    cursor = 0
    for idx, piece in enumerate(raw_pieces):
        pos = text.find(piece, cursor)
        if pos == -1:
            pos = cursor
        end = min(len(text), pos + len(piece))
        if idx > 0 and overlap > 0 and spans:
            prev_text = spans[-1][0]
            tail = prev_text[-overlap:].lstrip()
            merged = f"{tail} {piece}".strip() if tail and not piece.startswith(tail) else piece
            spans.append((merged, max(0, pos - len(tail)), end))
        else:
            spans.append((piece, pos, end))
        cursor = end
    return spans


def _split_sentences(text: str) -> list[tuple[str, int, int]]:
    """Split text into sentences with character offsets."""
    spans: list[tuple[str, int, int]] = []
    start = 0
    for match in re.finditer(r"(?<=[.!?])\s+|\n{2,}", text):
        end = match.start()
        sent = text[start:end].strip()
        if sent:
            spans.append((sent, start, end))
        start = match.end()
    tail = text[start:].strip()
    if tail:
        spans.append((tail, start, len(text)))
    return spans


def _split_sentence(text: str, chunk_size: int, overlap: int) -> list[tuple[str, int, int]]:
    """Pack sentences up to chunk_size characters with overlap in characters."""
    sents = _split_sentences(text)
    if not sents:
        return []

    chunks: list[tuple[str, int, int]] = []
    i = 0
    while i < len(sents):
        current_sents: list[tuple[str, int, int]] = []
        total_len = 0
        j = i
        while j < len(sents):
            s_text, s_start, s_end = sents[j]
            added = len(s_text) + (1 if current_sents else 0)
            if current_sents and total_len + added > chunk_size:
                break
            current_sents.append((s_text, s_start, s_end))
            total_len += added
            j += 1

        chunk_text = " ".join(s[0] for s in current_sents)
        chunks.append((chunk_text, current_sents[0][1], current_sents[-1][2]))

        if j >= len(sents):
            break

        # Step back for sentence-level overlap within char budget
        if overlap > 0:
            back_len = 0
            k = j - 1
            while k > i and back_len + len(sents[k][0]) <= overlap:
                back_len += len(sents[k][0]) + 1
                k -= 1
            i = max(i + 1, k + 1)
        else:
            i = j

    return chunks


def _pages_for_span(
    char_start: int,
    char_end: int,
    page_offsets: list[tuple[int, int, int]],
) -> list[int]:
    pages = [
        page_num
        for p_start, p_end, page_num in page_offsets
        if p_end > char_start and p_start < char_end
    ]
    return sorted(set(pages))


def chunk_document_pages(
    pages: list[dict[str, Any]],
    config: ChunkConfig,
) -> list[dict[str, Any]]:
    """Chunk all pages belonging to a single document."""
    non_empty = [
        p for p in sorted(pages, key=lambda r: r["pdf_page_number"])
        if p.get("text_cleaned", "").strip()
    ]
    if not non_empty:
        return []

    doc_id = non_empty[0]["doc_id"]
    title = non_empty[0].get("title", "")
    topic = non_empty[0].get("topic", "")

    splitter = {
        "fixed_token": _split_fixed_token,
        "recursive_char": _split_recursive_char,
        "sentence": _split_sentence,
    }[config.strategy]

    chunks: list[dict[str, Any]] = []

    if config.cross_page:
        parts: list[str] = []
        page_offsets: list[tuple[int, int, int]] = []
        cursor = 0
        for p in non_empty:
            txt = p["text_cleaned"].strip()
            if parts:
                parts.append("\n\n")
                cursor += 2
            p_start = cursor
            parts.append(txt)
            cursor += len(txt)
            page_offsets.append((p_start, cursor, p["pdf_page_number"]))
        full_text = "".join(parts)

        for idx, (c_text, c_start, c_end) in enumerate(
            splitter(full_text, config.chunk_size, config.overlap)
        ):
            src_pages = _pages_for_span(c_start, c_end, page_offsets)
            chunks.append(
                {
                    "chunk_id": f"{doc_id}-{config.strategy}-{config.chunk_size}-{idx:05d}",
                    "doc_id": doc_id,
                    "title": title,
                    "topic": topic,
                    "source_page_numbers": src_pages,
                    "chunk_text": c_text,
                    "chunking_strategy": config.strategy,
                    "chunk_size": config.chunk_size,
                    "overlap": config.overlap,
                }
            )
    else:
        chunk_idx = 0
        for p in non_empty:
            txt = p["text_cleaned"].strip()
            pg_num = p["pdf_page_number"]
            for c_text, _, _ in splitter(txt, config.chunk_size, config.overlap):
                chunks.append(
                    {
                        "chunk_id": f"{doc_id}-{config.strategy}-{config.chunk_size}-{chunk_idx:05d}",
                        "doc_id": doc_id,
                        "title": title,
                        "topic": topic,
                        "source_page_numbers": [pg_num],
                        "chunk_text": c_text,
                        "chunking_strategy": config.strategy,
                        "chunk_size": config.chunk_size,
                        "overlap": config.overlap,
                    }
                )
                chunk_idx += 1

    return chunks


def chunk_corpus(
    page_records: list[dict[str, Any]],
    config: ChunkConfig,
) -> list[dict[str, Any]]:
    """Chunk an entire corpus grouped by doc_id."""
    by_doc: dict[str, list[dict[str, Any]]] = {}
    for rec in page_records:
        by_doc.setdefault(rec["doc_id"], []).append(rec)

    all_chunks: list[dict[str, Any]] = []
    for doc_id in sorted(by_doc):
        all_chunks.extend(chunk_document_pages(by_doc[doc_id], config))
    return all_chunks


def load_pages(path: Path) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def save_chunks(chunks: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")
