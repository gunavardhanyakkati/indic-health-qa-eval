"""Query translation interfaces for native vs translate-then-retrieve comparison."""

from __future__ import annotations

import json
import os
import time
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass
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


class BaseTranslator(ABC):
    """Abstract translator interface."""

    provider_name: str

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
    """Upper-bound reference translator using paired English questions by base_id.

    Used to quantify the theoretical ceiling of translate-then-retrieve when no
    external translation API or GPU model is available.
    """

    provider_name = "oracle_paired_en"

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
        )


class OpenAICompatibleTranslator(BaseTranslator):
    """API-backed translator using an OpenAI-compatible endpoint via env vars."""

    provider_name = "openai_compatible"

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str = "gpt-4o-mini",
    ) -> None:
        self.api_key = api_key or os.getenv("TRANSLATION_API_KEY") or os.getenv("LLM_API_KEY")
        if not self.api_key:
            raise ValueError(
                "No TRANSLATION_API_KEY or LLM_API_KEY found in environment."
            )
        self.base_url = (base_url or os.getenv("LLM_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self.model = model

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
            "Preserve all medical terms, drug names, and numbers accurately. "
            "Return only the translated question.\n\n"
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
            provider=f"{self.provider_name}:{self.model}",
            latency_ms=dt_ms,
            estimated_cost_usd=est_cost,
        )
