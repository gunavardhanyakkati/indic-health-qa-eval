"""FAISS-based dense retrieval using normalized embeddings and inner product."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import faiss
import numpy as np

from src.embeddings.embedder import BaseEmbedder, l2_normalize

logger = logging.getLogger(__name__)


@dataclass
class RetrievedChunk:
    chunk_id: str
    doc_id: str
    source_page_numbers: list[int]
    chunk_text: str
    score: float
    rank: int
    metadata: dict[str, Any]


class DenseFaissRetriever:
    """Reusable FAISS IndexFlatIP retriever over L2-normalized chunk embeddings."""

    def __init__(
        self,
        embedder: BaseEmbedder,
        chunks: list[dict[str, Any]],
        index: faiss.IndexFlatIP,
    ) -> None:
        self.embedder = embedder
        self.chunks = chunks
        self.index = index

    @classmethod
    def build(
        cls,
        chunks: list[dict[str, Any]],
        embedder: BaseEmbedder,
        batch_size: int = 32,
    ) -> "DenseFaissRetriever":
        if not chunks:
            raise ValueError("Cannot build DenseFaissRetriever with 0 chunks")
        cids = [c["chunk_id"] for c in chunks]
        if len(cids) != len(set(cids)):
            raise ValueError("Duplicate chunk_id detected in DenseFaissRetriever.build")
        texts = [c["chunk_text"] for c in chunks]
        embeddings = l2_normalize(embedder.encode_passages(texts, batch_size=batch_size))
        dim = embeddings.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(embeddings)
        logger.info(
            "Built FAISS IndexFlatIP (%d vectors, dim=%d, model=%s)",
            index.ntotal,
            dim,
            embedder.model_name,
        )
        return cls(embedder=embedder, chunks=chunks, index=index)

    def retrieve(self, query: str, top_k: int = 10) -> list[RetrievedChunk]:
        q_vec = l2_normalize(self.embedder.encode_queries([query]))
        k = min(top_k, len(self.chunks))
        scores, indices = self.index.search(q_vec, k)
        results: list[RetrievedChunk] = []
        for rank_idx, (idx, score) in enumerate(zip(indices[0], scores[0]), start=1):
            if idx < 0:
                continue
            chunk = self.chunks[int(idx)]
            results.append(
                RetrievedChunk(
                    chunk_id=chunk["chunk_id"],
                    doc_id=chunk["doc_id"],
                    source_page_numbers=chunk["source_page_numbers"],
                    chunk_text=chunk["chunk_text"],
                    score=float(score),
                    rank=rank_idx,
                    metadata=chunk,
                )
            )
        return results

    def retrieve_batch(
        self,
        queries: Sequence[str],
        top_k: int = 10,
        batch_size: int = 32,
    ) -> list[list[RetrievedChunk]]:
        if not queries:
            return []
        q_vecs = l2_normalize(self.embedder.encode_queries(queries, batch_size=batch_size))
        k = min(top_k, len(self.chunks))
        scores, indices = self.index.search(q_vecs, k)
        all_results: list[list[RetrievedChunk]] = []
        for row_scores, row_indices in zip(scores, indices):
            row: list[RetrievedChunk] = []
            for rank_idx, (idx, score) in enumerate(zip(row_indices, row_scores), start=1):
                if idx < 0:
                    continue
                chunk = self.chunks[int(idx)]
                row.append(
                    RetrievedChunk(
                        chunk_id=chunk["chunk_id"],
                        doc_id=chunk["doc_id"],
                        source_page_numbers=chunk["source_page_numbers"],
                        chunk_text=chunk["chunk_text"],
                        score=float(score),
                        rank=rank_idx,
                        metadata=chunk,
                    )
                )
            all_results.append(row)
        return all_results

    def save(self, index_dir: Path) -> None:
        index_dir.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(index_dir / "index.faiss"))
        with open(index_dir / "chunks.jsonl", "w", encoding="utf-8") as f:
            for c in self.chunks:
                f.write(json.dumps(c, ensure_ascii=False) + "\n")

    @classmethod
    def load(cls, index_dir: Path, embedder: BaseEmbedder) -> "DenseFaissRetriever":
        index = faiss.read_index(str(index_dir / "index.faiss"))
        with open(index_dir / "chunks.jsonl", encoding="utf-8") as f:
            chunks = [json.loads(line) for line in f if line.strip()]
        return cls(embedder=embedder, chunks=chunks, index=index)
