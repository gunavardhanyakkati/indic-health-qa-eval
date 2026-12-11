"""BM25 sparse retrieval using rank-bm25."""

from __future__ import annotations

import re
from typing import Any

import numpy as np
from rank_bm25 import BM25Okapi

from src.retrieval.dense import RetrievedChunk


def tokenize_bm25(text: str) -> list[str]:
    """Lowercase alphanumeric word tokenization for BM25."""
    return re.findall(r"\w+", text.lower())


class BM25Retriever:
    """BM25Okapi retriever over chunked corpus passages."""

    def __init__(self, chunks: list[dict[str, Any]]) -> None:
        if not chunks:
            raise ValueError("Cannot build BM25Retriever with 0 chunks")
        cids = [c["chunk_id"] for c in chunks]
        if len(cids) != len(set(cids)):
            raise ValueError("Duplicate chunk_id detected in BM25Retriever input")
        self.chunks = chunks
        self._tokenized_corpus = [tokenize_bm25(c["chunk_text"]) for c in chunks]
        self._bm25 = BM25Okapi(self._tokenized_corpus)

    def retrieve(self, query: str, top_k: int = 10) -> list[RetrievedChunk]:
        tokens = tokenize_bm25(query)
        if not tokens:
            return []
        scores = np.asarray(self._bm25.get_scores(tokens), dtype=np.float64)
        k = min(top_k, len(self.chunks))
        # Stable argsort on negated scores breaks ties deterministically by corpus order.
        top_indices = np.argsort(-scores, kind="stable")[:k]
        results: list[RetrievedChunk] = []
        for rank_idx, idx in enumerate(top_indices, start=1):
            chunk = self.chunks[int(idx)]
            results.append(
                RetrievedChunk(
                    chunk_id=chunk["chunk_id"],
                    doc_id=chunk["doc_id"],
                    source_page_numbers=chunk["source_page_numbers"],
                    chunk_text=chunk["chunk_text"],
                    score=float(scores[int(idx)]),
                    rank=rank_idx,
                    metadata=chunk,
                )
            )
        return results
