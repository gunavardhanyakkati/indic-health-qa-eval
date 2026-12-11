"""Second-stage rerankers for retrieved candidate passages."""

from __future__ import annotations

import logging
import re
from abc import ABC, abstractmethod
from typing import Sequence

from src.retrieval.dense import RetrievedChunk

logger = logging.getLogger(__name__)


class BaseReranker(ABC):
    """Abstract second-stage reranker."""

    model_name: str

    @abstractmethod
    def rerank(
        self,
        query: str,
        candidates: Sequence[RetrievedChunk],
        top_k: int = 10,
    ) -> list[RetrievedChunk]:
        """Rerank candidate chunks and return top_k sorted by descending score."""


class LexicalOverlapReranker(BaseReranker):
    """CPU-friendly reranker combining first-stage score with lexical/numeric overlap."""

    def __init__(self, first_stage_weight: float = 0.6) -> None:
        self.model_name = "lexical-overlap-reranker"
        self.first_stage_weight = first_stage_weight

    @staticmethod
    def _tokens(text: str) -> set[str]:
        return set(re.findall(r"\w+", text.lower()))

    @staticmethod
    def _numbers(text: str) -> set[str]:
        return set(re.findall(r"\d+(?:\.\d+)?", text))

    def rerank(
        self,
        query: str,
        candidates: Sequence[RetrievedChunk],
        top_k: int = 10,
    ) -> list[RetrievedChunk]:
        if not candidates:
            return []
        q_toks = self._tokens(query)
        q_nums = self._numbers(query)

        raw_scores = [c.score for c in candidates]
        lo, hi = min(raw_scores), max(raw_scores)

        rescored: list[tuple[float, RetrievedChunk]] = []
        for cand in candidates:
            norm_first = (cand.score - lo) / (hi - lo) if hi - lo > 1e-12 else 1.0
            c_toks = self._tokens(cand.chunk_text)
            tok_overlap = len(q_toks & c_toks) / max(1, len(q_toks))
            c_nums = self._numbers(cand.chunk_text)
            num_bonus = (len(q_nums & c_nums) / len(q_nums)) if q_nums else 0.0
            lex_score = 0.75 * tok_overlap + 0.25 * num_bonus
            combined = (
                self.first_stage_weight * norm_first
                + (1.0 - self.first_stage_weight) * lex_score
            )
            rescored.append((combined, cand))

        rescored.sort(key=lambda x: x[0], reverse=True)
        out: list[RetrievedChunk] = []
        for rank_idx, (score, cand) in enumerate(rescored[:top_k], start=1):
            out.append(
                RetrievedChunk(
                    chunk_id=cand.chunk_id,
                    doc_id=cand.doc_id,
                    source_page_numbers=cand.source_page_numbers,
                    chunk_text=cand.chunk_text,
                    score=float(score),
                    rank=rank_idx,
                    metadata=cand.metadata,
                )
            )
        return out


class CrossEncoderReranker(BaseReranker):
    """Cross-encoder reranker backed by sentence-transformers (CPU or Colab GPU)."""

    def __init__(
        self,
        model_name: str = "BAAI/bge-reranker-v2-m3",
        device: str | None = None,
    ) -> None:
        try:
            from sentence_transformers import CrossEncoder
        except ImportError as exc:
            raise ImportError(
                "sentence-transformers is required for CrossEncoderReranker. "
                "Install it in Colab or your local env: pip install sentence-transformers torch"
            ) from exc

        self.model_name = model_name
        logger.info("Loading CrossEncoder model: %s", model_name)
        self._model = CrossEncoder(model_name, device=device)

    def rerank(
        self,
        query: str,
        candidates: Sequence[RetrievedChunk],
        top_k: int = 10,
    ) -> list[RetrievedChunk]:
        if not candidates:
            return []
        pairs = [(query, c.chunk_text) for c in candidates]
        scores = self._model.predict(pairs, show_progress_bar=False)
        paired = sorted(
            zip(scores, candidates),
            key=lambda x: float(x[0]),
            reverse=True,
        )
        out: list[RetrievedChunk] = []
        for rank_idx, (score, cand) in enumerate(paired[:top_k], start=1):
            out.append(
                RetrievedChunk(
                    chunk_id=cand.chunk_id,
                    doc_id=cand.doc_id,
                    source_page_numbers=cand.source_page_numbers,
                    chunk_text=cand.chunk_text,
                    score=float(score),
                    rank=rank_idx,
                    metadata=cand.metadata,
                )
            )
        return out


def build_reranker(name: str, device: str | None = None) -> BaseReranker:
    if name == "lexical-overlap-reranker":
        return LexicalOverlapReranker()
    return CrossEncoderReranker(model_name=name, device=device)
