"""Hybrid retrieval combining dense and sparse (BM25) retrieval."""

from __future__ import annotations

from typing import Literal

from src.retrieval.bm25 import BM25Retriever
from src.retrieval.dense import DenseFaissRetriever, RetrievedChunk

FusionMethod = Literal["rrf", "weighted"]


def _min_max_norm(scores: dict[str, float]) -> dict[str, float]:
    if not scores:
        return {}
    vals = list(scores.values())
    lo, hi = min(vals), max(vals)
    if hi - lo < 1e-12:
        return {k: 1.0 if hi > 0 else 0.0 for k in scores}
    return {k: (v - lo) / (hi - lo) for k, v in scores.items()}


class HybridRetriever:
    """Combines DenseFaissRetriever and BM25Retriever via RRF or weighted fusion."""

    def __init__(
        self,
        dense: DenseFaissRetriever,
        sparse: BM25Retriever,
        fusion: FusionMethod = "rrf",
        alpha: float = 0.5,
        rrf_k: int = 60,
        candidate_k: int = 30,
    ) -> None:
        self.dense = dense
        self.sparse = sparse
        self.fusion = fusion
        self.alpha = alpha
        self.rrf_k = rrf_k
        self.candidate_k = candidate_k

    def retrieve(self, query: str, top_k: int = 10) -> list[RetrievedChunk]:
        k_cand = max(top_k, self.candidate_k)
        dense_hits = self.dense.retrieve(query, top_k=k_cand)
        sparse_hits = self.sparse.retrieve(query, top_k=k_cand)

        by_id: dict[str, RetrievedChunk] = {}
        for h in dense_hits:
            by_id[h.chunk_id] = h
        for h in sparse_hits:
            by_id.setdefault(h.chunk_id, h)

        fused_scores: dict[str, float] = {}
        if self.fusion == "rrf":
            for h in dense_hits:
                fused_scores[h.chunk_id] = fused_scores.get(h.chunk_id, 0.0) + (
                    self.alpha * (1.0 / (self.rrf_k + h.rank))
                )
            for h in sparse_hits:
                fused_scores[h.chunk_id] = fused_scores.get(h.chunk_id, 0.0) + (
                    (1.0 - self.alpha) * (1.0 / (self.rrf_k + h.rank))
                )
        else:
            d_norm = _min_max_norm({h.chunk_id: h.score for h in dense_hits})
            s_norm = _min_max_norm({h.chunk_id: h.score for h in sparse_hits})
            for cid in by_id:
                fused_scores[cid] = self.alpha * d_norm.get(cid, 0.0) + (
                    1.0 - self.alpha
                ) * s_norm.get(cid, 0.0)

        ranked = sorted(fused_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
        results: list[RetrievedChunk] = []
        for rank_idx, (cid, score) in enumerate(ranked, start=1):
            base = by_id[cid]
            results.append(
                RetrievedChunk(
                    chunk_id=base.chunk_id,
                    doc_id=base.doc_id,
                    source_page_numbers=base.source_page_numbers,
                    chunk_text=base.chunk_text,
                    score=float(score),
                    rank=rank_idx,
                    metadata=base.metadata,
                )
            )
        return results
