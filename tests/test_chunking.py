"""Unit tests for Phase 3 chunking strategies."""

from __future__ import annotations

import pytest

from src.chunking.chunker import ChunkConfig, chunk_corpus, chunk_document_pages


def _make_page(doc_id: str, page_num: int, text: str) -> dict:
    return {
        "doc_id": doc_id,
        "title": f"Title {doc_id}",
        "topic": "immunization",
        "pdf_page_number": page_num,
        "text_cleaned": text,
    }


def test_empty_pages_skipped() -> None:
    pages = [
        _make_page("DOC-1", 1, ""),
        _make_page("DOC-1", 2, "   \n\t  "),
        _make_page("DOC-1", 3, "Valid content on page three."),
    ]
    cfg = ChunkConfig(strategy="fixed_token", chunk_size=256, overlap=32)
    chunks = chunk_document_pages(pages, cfg)
    assert len(chunks) == 1
    assert chunks[0]["source_page_numbers"] == [3]


def test_fixed_token_boundaries_and_overlap() -> None:
    words = [f"w{i}" for i in range(20)]
    pages = [_make_page("DOC-1", 5, " ".join(words))]
    cfg = ChunkConfig(strategy="fixed_token", chunk_size=10, overlap=3)
    chunks = chunk_document_pages(pages, cfg)

    assert len(chunks) == 3
    assert chunks[0]["chunk_text"].split() == words[0:10]
    assert chunks[1]["chunk_text"].split() == words[7:17]
    assert chunks[2]["chunk_text"].split() == words[14:20]
    # Check overlap between chunk 0 and chunk 1
    assert chunks[0]["chunk_text"].split()[-3:] == chunks[1]["chunk_text"].split()[:3]


def test_metadata_preservation() -> None:
    pages = [_make_page("DOC-003", 41, "At birth - Hep B, bOPV, BCG.")]
    cfg = ChunkConfig(strategy="sentence", chunk_size=512, overlap=64)
    chunks = chunk_corpus(pages, cfg)
    assert len(chunks) == 1
    c = chunks[0]
    assert c["chunk_id"].startswith("DOC-003-sentence-512-")
    assert c["doc_id"] == "DOC-003"
    assert c["title"] == "Title DOC-003"
    assert c["topic"] == "immunization"
    assert c["source_page_numbers"] == [41]
    assert c["chunking_strategy"] == "sentence"
    assert c["chunk_size"] == 512
    assert c["overlap"] == 64


def test_recursive_char_and_cross_page_provenance() -> None:
    pages = [
        _make_page("DOC-X", 1, "Alpha paragraph one.\n\nBeta paragraph two."),
        _make_page("DOC-X", 2, "Gamma paragraph three.\n\nDelta paragraph four."),
    ]
    cfg = ChunkConfig(strategy="recursive_char", chunk_size=45, overlap=10, cross_page=True)
    chunks = chunk_document_pages(pages, cfg)
    assert len(chunks) >= 2
    all_pages = {p for c in chunks for p in c["source_page_numbers"]}
    assert all_pages == {1, 2}


def test_sentence_chunker_respects_boundaries() -> None:
    text = "First sentence here. Second sentence here. Third sentence here. Fourth sentence here."
    pages = [_make_page("DOC-S", 10, text)]
    cfg = ChunkConfig(strategy="sentence", chunk_size=45, overlap=22)
    chunks = chunk_document_pages(pages, cfg)
    assert len(chunks) >= 2
    for c in chunks:
        assert c["chunk_text"].endswith(".")


def test_invalid_chunk_config_raises() -> None:
    with pytest.raises(ValueError):
        ChunkConfig(strategy="fixed_token", chunk_size=0, overlap=0)
    with pytest.raises(ValueError):
        ChunkConfig(strategy="fixed_token", chunk_size=100, overlap=100)
