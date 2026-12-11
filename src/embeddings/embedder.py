"""Reusable normalized embedding interfaces for CPU and GPU environments.

Supports:
  - hashing-ngram: Lightweight deterministic CPU-only character+word n-gram embedder
    for offline testing and fast lexical-hash baselines.
  - intfloat/multilingual-e5-base (with 'query: ' / 'passage: ' prefixes)
  - BAAI/bge-m3
  - sentence-transformers/paraphrase-multilingual-mpnet-base-v2
"""

from __future__ import annotations

import hashlib
import logging
import re
from abc import ABC, abstractmethod
from typing import Sequence

import numpy as np

logger = logging.getLogger(__name__)


def l2_normalize(vectors: np.ndarray) -> np.ndarray:
    """L2-normalize rows of a 2D float32 array safely."""
    arr = np.asarray(vectors, dtype=np.float32)
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    norms = np.where(norms == 0.0, 1.0, norms)
    return arr / norms


class BaseEmbedder(ABC):
    """Abstract interface for text embedding models."""

    model_name: str

    @abstractmethod
    def encode_passages(self, texts: Sequence[str], batch_size: int = 32) -> np.ndarray:
        """Encode corpus passages into L2-normalized float32 vectors."""

    @abstractmethod
    def encode_queries(self, texts: Sequence[str], batch_size: int = 32) -> np.ndarray:
        """Encode queries into L2-normalized float32 vectors."""


class HashingNgramEmbedder(BaseEmbedder):
    """Deterministic, zero-dependency CPU embedder using hashed word + char n-grams."""

    def __init__(self, dim: int = 768, model_name: str = "hashing-ngram-768") -> None:
        self.dim = dim
        self.model_name = model_name

    def _featurize(self, text: str) -> np.ndarray:
        vec = np.zeros(self.dim, dtype=np.float32)
        norm_text = re.sub(r"\s+", " ", text.lower()).strip()
        if not norm_text:
            return vec

        words = re.findall(r"\w+", norm_text)
        features: list[tuple[str, float]] = [(f"w:{w}", 1.0) for w in words]
        # Add character 3-4 grams for cross-script/morphological robustness
        padded = f" {norm_text} "
        for n in (3, 4):
            for i in range(max(0, len(padded) - n + 1)):
                features.append((f"c{n}:{padded[i : i + n]}", 0.35))

        for feat, weight in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dim
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign * weight

        return vec

    def _encode(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        mat = np.vstack([self._featurize(t) for t in texts])
        return l2_normalize(mat)

    def encode_passages(self, texts: Sequence[str], batch_size: int = 32) -> np.ndarray:
        return self._encode(texts)

    def encode_queries(self, texts: Sequence[str], batch_size: int = 32) -> np.ndarray:
        return self._encode(texts)


class SentenceTransformerEmbedder(BaseEmbedder):
    """Wrapper around sentence_transformers with model-specific prefixes (e.g., E5)."""

    def __init__(
        self,
        model_name: str = "intfloat/multilingual-e5-base",
        device: str | None = None,
    ) -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise ImportError(
                "sentence-transformers is not installed in this environment. "
                "Install it in Colab or your GPU/local env with: "
                "pip install sentence-transformers torch"
            ) from exc

        self.model_name = model_name
        self._is_e5 = "e5" in model_name.lower()
        logger.info("Loading SentenceTransformer model: %s", model_name)
        self._model = SentenceTransformer(model_name, device=device)

    def encode_passages(self, texts: Sequence[str], batch_size: int = 32) -> np.ndarray:
        formatted = [f"passage: {t}" for t in texts] if self._is_e5 else list(texts)
        emb = self._model.encode(
            formatted,
            batch_size=batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(emb, dtype=np.float32)

    def encode_queries(self, texts: Sequence[str], batch_size: int = 32) -> np.ndarray:
        formatted = [f"query: {t}" for t in texts] if self._is_e5 else list(texts)
        emb = self._model.encode(
            formatted,
            batch_size=batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(emb, dtype=np.float32)


def build_embedder(model_name: str, device: str | None = None) -> BaseEmbedder:
    """Factory returning an embedder by name."""
    if model_name.startswith("hashing-ngram"):
        return HashingNgramEmbedder(model_name=model_name)
    return SentenceTransformerEmbedder(model_name=model_name, device=device)
