"""Unit tests for Phase 5 BM25 and Hybrid retrieval."""

from __future__ import annotations

from src.embeddings.embedder import HashingNgramEmbedder
from src.retrieval.bm25 import BM25Retriever
from src.retrieval.dense import DenseFaissRetriever
from src.retrieval.hybrid import HybridRetriever


def _sample_chunks() -> list[dict]:
    return [
        {
            "chunk_id": "C1",
            "doc_id": "DOC-003",
            "source_page_numbers": [41],
            "chunk_text": "At birth administer Hep B, bOPV, and BCG vaccines under UIP.",
        },
        {
            "chunk_id": "C2",
            "doc_id": "DOC-001",
            "source_page_numbers": [15],
            "chunk_text": "BPaLM regimen contains bedaquiline, pretomanid, linezolid, and moxifloxacin.",
        },
        {
            "chunk_id": "C3",
            "doc_id": "DOC-002",
            "source_page_numbers": [50],
            "chunk_text": "Pregnant women take daily one Red-IFA tablet for 180 days.",
        },
    ]


def test_bm25_retriever_basic() -> None:
    bm25 = BM25Retriever(_sample_chunks())
    hits = bm25.retrieve("bedaquiline pretomanid BPaLM", top_k=2)
    assert len(hits) == 2
    assert hits[0].chunk_id == "C2"


def test_hybrid_retriever_rrf_and_weighted() -> None:
    chunks = _sample_chunks()
    dense = DenseFaissRetriever.build(chunks, HashingNgramEmbedder())
    sparse = BM25Retriever(chunks)

    for fusion in ("rrf", "weighted"):
        hybrid = HybridRetriever(dense=dense, sparse=sparse, fusion=fusion, alpha=0.5)
        hits = hybrid.retrieve("Red-IFA tablet 180 days pregnant women", top_k=2)
        assert len(hits) == 2
        assert hits[0].chunk_id == "C3"
