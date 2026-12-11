"""Query translation interfaces for native vs translate-then-retrieve comparison.

Distinguishes:
  - OracleEnglishTranslator: Theoretical upper bound using paired English questions
    by base_id (NOT real machine translation).
  - OpenAICompatibleTranslator: Genuine API-backed machine translation.
  - CachedTranslator: Disk-backed cache wrapper to avoid duplicate API calls/costs.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class TranslationResult:
    source_text: str
    translated_text: str
    source_lang: str
    target_lang: str
    provider: str
    latency_ms: float = 0.0
    estimated_cost_usd: float = 0.0
    cache_hit: bool = False
    is_oracle: bool = False


class BaseTranslator(ABC):
    """Abstract translator interface."""

    provider_name: str
    model: str = ""
    base_url: str = ""
    is_oracle: bool = False

    @abstractmethod
    def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str = "en",
        base_id: str | None = None,
    ) -> TranslationResult:
        """Translate query text from source_lang to target_lang."""


class OracleEnglishTranslator(BaseTranslator):
    """ORACLE UPPER BOUND ONLY (not real machine translation).

    Looks up the paired English question by base_id to measure the theoretical
    ceiling of translate-then-retrieve when translation is error-free.
    """

    provider_name = "oracle_paired_en_upper_bound"
    is_oracle = True

    def __init__(self, questions: list[dict[str, Any]]) -> None:
        self._en_by_base: dict[str, str] = {
            q["base_id"]: q["question"]
            for q in questions
            if q.get("question_language") == "en"
        }

    def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str = "en",
        base_id: str | None = None,
    ) -> TranslationResult:
        t0 = time.perf_counter()
        if source_lang == target_lang:
            out = text
        elif base_id and base_id in self._en_by_base:
            out = self._en_by_base[base_id]
        else:
            out = text
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return TranslationResult(
            source_text=text,
            translated_text=out,
            source_lang=source_lang,
            target_lang=target_lang,
            provider=self.provider_name,
            latency_ms=dt_ms,
            estimated_cost_usd=0.0,
            cache_hit=False,
            is_oracle=True,
        )


class OpenAICompatibleTranslator(BaseTranslator):
    """Genuine API-backed translator using an OpenAI-compatible endpoint via env vars."""

    provider_name = "openai_compatible"
    is_oracle = False

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str = "gpt-4o-mini",
    ) -> None:
        self.api_key = (
            api_key or os.getenv("TRANSLATION_API_KEY") or os.getenv("LLM_API_KEY")
        )
        if not self.api_key:
            raise ValueError(
                "No TRANSLATION_API_KEY or LLM_API_KEY found in environment."
            )
        self.base_url = (
            base_url or os.getenv("LLM_BASE_URL") or "https://api.openai.com/v1"
        ).rstrip("/")
        self.model = model
        self.provider_name = f"openai_compatible:{model}"

    def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str = "en",
        base_id: str | None = None,
    ) -> TranslationResult:
        if source_lang == target_lang:
            return TranslationResult(
                source_text=text,
                translated_text=text,
                source_lang=source_lang,
                target_lang=target_lang,
                provider=self.provider_name,
            )

        prompt = (
            f"Translate the following {source_lang} public-health question into {target_lang}. "
            "Strictly preserve all numbers, units (mg, mcg, ml, g/dL, °C), abbreviations "
            "(UIP, BPaLM, MDR-TB, RR-TB, ILR, IFA, AEFI, WHO), medical terminology, and "
            "named entities. Return only the translated question.\n\n"
            f"{text}"
        )
        payload = {
            "model": self.model,
            "temperature": 0.0,
            "messages": [{"role": "user", "content": prompt}],
        }
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        t0 = time.perf_counter()
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        dt_ms = (time.perf_counter() - t0) * 1000.0
        translated = body["choices"][0]["message"]["content"].strip()
        usage = body.get("usage", {})
        est_cost = (
            usage.get("prompt_tokens", 0) * 0.15e-6
            + usage.get("completion_tokens", 0) * 0.60e-6
        )
        return TranslationResult(
            source_text=text,
            translated_text=translated,
            source_lang=source_lang,
            target_lang=target_lang,
            provider=self.provider_name,
            latency_ms=dt_ms,
            estimated_cost_usd=est_cost,
            cache_hit=False,
            is_oracle=False,
        )


class CachedTranslator(BaseTranslator):
    """Disk-cached wrapper around any BaseTranslator to avoid repeated API cost."""

    def __init__(
        self,
        inner: BaseTranslator,
        cache_path: Path = Path("data/processed/translation_cache.json"),
    ) -> None:
        self.inner = inner
        self.provider_name = inner.provider_name
        self.is_oracle = inner.is_oracle
        self.cache_path = cache_path
        self._cache: dict[str, dict[str, Any]] = {}
        if self.cache_path.exists():
            with open(self.cache_path, encoding="utf-8") as f:
                self._cache = json.load(f)

    def _normalized_endpoint(self) -> str:
        return str(getattr(self.inner, "base_url", "") or "").strip().rstrip("/").lower()

    def _model_id(self) -> str:
        return str(getattr(self.inner, "model", "") or "")

    def _make_key(self, text: str, source_lang: str, target_lang: str) -> str:
        payload = json.dumps(
            {
                "provider": self.provider_name,
                "model": self._model_id(),
                "endpoint": self._normalized_endpoint(),
                "source_lang": source_lang,
                "target_lang": target_lang,
                "text": text,
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _save_cache(self) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.cache_path, "w", encoding="utf-8") as f:
            json.dump(self._cache, f, ensure_ascii=False, indent=2)

    def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str = "en",
        base_id: str | None = None,
    ) -> TranslationResult:
        if source_lang == target_lang:
            return TranslationResult(
                source_text=text,
                translated_text=text,
                source_lang=source_lang,
                target_lang=target_lang,
                provider=self.provider_name,
                cache_hit=True,
                is_oracle=self.is_oracle,
            )

        key = self._make_key(text, source_lang, target_lang)
        if key in self._cache:
            entry = self._cache[key]
            return TranslationResult(
                source_text=text,
                translated_text=entry["translated_text"],
                source_lang=source_lang,
                target_lang=target_lang,
                provider=self.provider_name,
                latency_ms=0.0,
                estimated_cost_usd=0.0,
                cache_hit=True,
                is_oracle=self.is_oracle,
            )

        res = self.inner.translate(text, source_lang, target_lang, base_id=base_id)
        self._cache[key] = {
            "provider": self.provider_name,
            "model": self._model_id(),
            "endpoint": self._normalized_endpoint(),
            "source_lang": source_lang,
            "target_lang": target_lang,
            "source_text": text,
            "translated_text": res.translated_text,
        }
        self._save_cache()
        return res
