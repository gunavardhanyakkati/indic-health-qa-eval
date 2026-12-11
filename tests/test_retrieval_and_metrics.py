"""Unit tests for Phase 4 dense retrieval and evaluation metrics."""

from __future__ import annotations

import numpy as np
import pytest

from src.embeddings.embedder import HashingNgramEmbedder
from src.evaluation.metrics import (
    aggregate_metrics,
    grouped_bootstrap_ci,
    is_chunk_relevant,
    mrr_at_k,
    ndcg_at_k,
    recall_at_k,
    score_query_results,
)
from src.retrieval.bm25 import BM25Retriever
from src.retrieval.dense import DenseFaissRetriever


def test_hashing_embedder_normalized() -> None:
    emb = HashingNgramEmbedder()
    vecs = emb.encode_passages(["Hepatitis B vaccine at birth", "Bedaquiline regimen"])
    assert vecs.shape == (2, 768)
    norms = np.linalg.norm(vecs, axis=1)
    assert np.allclose(norms, 1.0, atol=1e-5)


def test_dense_faiss_retriever_save_load(tmp_path) -> None:
    chunks = [
        {
            "chunk_id": "C1",
            "doc_id": "DOC-003",
            "source_page_numbers": [41],
            "chunk_text": "At birth administer Hep B, bOPV, and BCG vaccines.",
        },
        {
            "chunk_id": "C2",
            "doc_id": "DOC-001",
            "source_page_numbers": [15],
            "chunk_text": "The 6-month BPaLM regimen contains bedaquiline, pretomanid, linezolid, moxifloxacin.",
        },
    ]
    emb = HashingNgramEmbedder()
    retriever = DenseFaissRetriever.build(chunks, emb)
    hits = retriever.retrieve("Which vaccines at birth BCG Hep B?", top_k=2)
    assert hits[0].chunk_id == "C1"

    idx_dir = tmp_path / "faiss_idx"
    retriever.save(idx_dir)
    loaded = DenseFaissRetriever.load(idx_dir, emb)
    hits2 = loaded.retrieve("BPaLM bedaquiline pretomanid", top_k=1)
    assert hits2[0].chunk_id == "C2"


def test_metrics_and_grouped_bootstrap() -> None:
    rels = [False, True, False, False, False]
    assert recall_at_k(rels, 1) == 0.0
    assert recall_at_k(rels, 5) == 1.0
    assert mrr_at_k(rels) == 0.5
    assert 0.0 < ndcg_at_k(rels, 10) < 1.0

    q1_en = {
        "question_id": "Q1-en",
        "base_id": "Q1",
        "doc_id": "DOC-003",
        "topic": "imm",
        "question_language": "en",
        "evidence_pages": [41],
        "answerable": True,
    }
    q1_hi = {**q1_en, "question_id": "Q1-hi", "question_language": "hi"}
    q2_en = {
        "question_id": "Q2-en",
        "base_id": "Q2",
        "doc_id": "DOC-001",
        "topic": "tb",
        "question_language": "en",
        "evidence_pages": [15],
        "answerable": True,
    }
    hit_c1 = {"chunk_id": "C1", "doc_id": "DOC-003", "source_page_numbers": [41], "chunk_text": "..."}
    hit_c2 = {"chunk_id": "C2", "doc_id": "DOC-001", "source_page_numbers": [15], "chunk_text": "..."}

    rows = [
        score_query_results(q1_en, [hit_c1], latency_ms=1.0),
        score_query_results(q1_hi, [hit_c2], latency_ms=1.0),
        score_query_results(q2_en, [hit_c2], latency_ms=1.0),
    ]
    agg = aggregate_metrics(rows)
    assert agg["n_queries"] == 3
    assert np.isclose(agg["recall_at_10"], 2.0 / 3.0)
    mean, lo, hi = grouped_bootstrap_ci(rows, "recall_at_10", n_bootstrap=200)
    assert lo <= mean <= hi


def test_retrieval_edge_cases() -> None:
    # Duplicate chunk_id rejected
    dup_chunks = [
        {"chunk_id": "C1", "doc_id": "D1", "source_page_numbers": [1], "chunk_text": "alpha"},
        {"chunk_id": "C1", "doc_id": "D1", "source_page_numbers": [2], "chunk_text": "beta"},
    ]
    with pytest.raises(ValueError, match="Duplicate chunk_id"):
        BM25Retriever(dup_chunks)
    with pytest.raises(ValueError, match="Duplicate chunk_id"):
        DenseFaissRetriever.build(dup_chunks, HashingNgramEmbedder())

    # BM25 deterministic tie-breaking preserves corpus order
    tie_chunks = [
        {"chunk_id": "C_first", "doc_id": "D1", "source_page_numbers": [1], "chunk_text": "vaccine schedule"},
        {"chunk_id": "C_second", "doc_id": "D1", "source_page_numbers": [2], "chunk_text": "vaccine schedule"},
    ]
    bm25 = BM25Retriever(tie_chunks)
    hits = bm25.retrieve("vaccine", top_k=2)
    assert [h.chunk_id for h in hits] == ["C_first", "C_second"]

    # Multi-page chunk relevance
    q = {"doc_id": "DOC-003", "evidence_pages": [48], "answerable": True}
    multi = {"chunk_id": "M1", "doc_id": "DOC-003", "source_page_numbers": [47, 48]}
    assert is_chunk_relevant(multi, q) is True

    # nDCG@10 edge cases: zero relevant, normal, corpus > retrieved, inconsistent
    assert ndcg_at_k([False, False], k=10) == 0.0
    assert ndcg_at_k([False, False], k=10, total_relevant=0) == 0.0
    assert ndcg_at_k([False, False], k=10, total_relevant=3) == 0.0
    assert ndcg_at_k([True, False], k=10) == 1.0
    assert ndcg_at_k([True, False], k=10, total_relevant=1) == 1.0
    assert ndcg_at_k([True, False], k=10, total_relevant=3) < 1.0

    with pytest.raises(ValueError, match="non-negative"):
        ndcg_at_k([False, False], k=10, total_relevant=-1)
    with pytest.raises(ValueError, match="cannot be smaller"):
        ndcg_at_k([True, True, False], k=10, total_relevant=1)
