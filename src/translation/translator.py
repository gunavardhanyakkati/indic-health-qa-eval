"""Query translation interfaces for native vs translate-then-retrieve comparison.

Distinguishes:
  - Identity pass-through (source_lang == target_lang, e.g. en -> en).
  - OracleEnglishTranslator: Theoretical upper bound using paired English questions
    by base_id (NOT real machine translation).
  - OpenAICompatibleTranslator: Genuine API-backed machine translation with strict
    response validation, bounded retries, and model-specific pricing metadata.
  - CachedTranslator: Disk-backed atomic cache wrapper preserving API metadata.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import os
import tempfile
import time
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_LANGUAGE_LABELS: dict[str, str] = {
    "en": "English",
    "hi": "Hindi",
    "te": "Telugu",
    "hinglish": "Hinglish (Romanized Hindi-English code-mixed)",
}

DEFAULT_PROMPT_TEMPLATE = (
    "Translate the following {source_label} public-health question into {target_label}. "
    "Strictly preserve all numbers, units (mg, mcg, ml, g/dL, °C), abbreviations "
    "(UIP, BPaLM, MDR-TB, RR-TB, ILR, IFA, AEFI, WHO), medical terminology, and "
    "named entities. Return only the translated question.\n\n"
    "{text}"
)


class TranslationError(RuntimeError):
    """Base error raised when translation fails and cannot proceed."""


class TranslationAPIError(TranslationError):
    """Raised when the upstream translation API fails after retries."""


class TranslationResponseError(TranslationError):
    """Raised when the translation API returns a malformed or empty response."""


@dataclass(frozen=True)
class ModelPricing:
    """Model-specific token pricing with documented provenance."""

    input_per_1m_usd: float
    output_per_1m_usd: float
    source: str
    verified_date: str


MODEL_PRICING_REGISTRY: dict[str, ModelPricing] = {
    "gpt-4o-mini": ModelPricing(
        input_per_1m_usd=0.15,
        output_per_1m_usd=0.60,
        source="https://openai.com/api/pricing/",
        verified_date="2026-12-11",
    ),
    "gpt-4.1-mini": ModelPricing(
        input_per_1m_usd=0.40,
        output_per_1m_usd=1.60,
        source="https://openai.com/api/pricing/",
        verified_date="2026-12-11",
    ),
    "gpt-4o": ModelPricing(
        input_per_1m_usd=2.50,
        output_per_1m_usd=10.00,
        source="https://openai.com/api/pricing/",
        verified_date="2026-12-11",
    ),
}


@dataclass
class TranslationResult:
    source_text: str
    translated_text: str
    source_lang: str
    target_lang: str
    provider: str
    translation_mode: str = "real_mt"
    is_identity: bool = False
    is_oracle: bool = False
    model: str = ""
    prompt_hash: str = ""
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
    usage_missing: bool = False
    latency_ms: float = 0.0
    api_latency_ms: float = 0.0
    cache_lookup_ms: float = 0.0
    estimated_cost_usd: float | None = 0.0
    pricing_source: str = ""
    pricing_date: str = ""
    finish_reason: str = ""
    cache_hit: bool = False


class BaseTranslator(ABC):
    """Abstract translator interface."""

    provider_name: str
    model: str = ""
    base_url: str = ""
    temperature: float = 0.0
    is_oracle: bool = False

    def prompt_hash(self) -> str:
        """Return a stable hash of the prompt configuration if applicable."""
        return ""

    @abstractmethod
    def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str = "en",
        base_id: str | None = None,
    ) -> TranslationResult:
        """Translate query text from source_lang to target_lang."""


def _make_identity_result(
    text: str,
    source_lang: str,
    target_lang: str,
    provider: str,
    model: str = "",
    prompt_hash: str = "",
    latency_ms: float = 0.0,
) -> TranslationResult:
    return TranslationResult(
        source_text=text,
        translated_text=text,
        source_lang=source_lang,
        target_lang=target_lang,
        provider=provider,
        translation_mode="identity",
        is_identity=True,
        is_oracle=False,
        model=model,
        prompt_hash=prompt_hash,
        prompt_tokens=0,
        completion_tokens=0,
        total_tokens=0,
        usage_missing=False,
        latency_ms=latency_ms,
        api_latency_ms=0.0,
        cache_lookup_ms=0.0,
        estimated_cost_usd=0.0,
        pricing_source="identity_no_api_call",
        pricing_date="",
        finish_reason="identity",
        cache_hit=False,
    )


class OracleEnglishTranslator(BaseTranslator):
    """ORACLE UPPER BOUND ONLY (not real machine translation).

    Looks up the paired English question by base_id to measure the theoretical
    ceiling of translate-then-retrieve when translation is error-free.
    """

    provider_name = "oracle_paired_en_upper_bound"
    is_oracle = True

    def __init__(self, questions: list[dict[str, Any]]) -> None:
        self._en_by_base: dict[str, str] = {}
        for q in questions:
            if q.get("question_language") != "en":
                continue
            bid = q.get("base_id")
            if not bid:
                raise ValueError("English question entry is missing 'base_id'.")
            if bid in self._en_by_base:
                raise ValueError(f"Duplicate English question for base_id={bid!r}.")
            self._en_by_base[bid] = q["question"]

    def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str = "en",
        base_id: str | None = None,
    ) -> TranslationResult:
        t0 = time.perf_counter()
        if source_lang == target_lang:
            dt_ms = (time.perf_counter() - t0) * 1000.0
            return _make_identity_result(
                text=text,
                source_lang=source_lang,
                target_lang=target_lang,
                provider=self.provider_name,
                latency_ms=dt_ms,
            )

        if not base_id:
            raise ValueError(
                f"OracleEnglishTranslator requires base_id for {source_lang!r} -> {target_lang!r}."
            )
        if base_id not in self._en_by_base:
            raise KeyError(
                f"OracleEnglishTranslator missing paired English question for base_id={base_id!r}."
            )
        out = self._en_by_base[base_id]
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return TranslationResult(
            source_text=text,
            translated_text=out,
            source_lang=source_lang,
            target_lang=target_lang,
            provider=self.provider_name,
            translation_mode="oracle_en",
            is_identity=False,
            is_oracle=True,
            model="",
            prompt_hash="",
            prompt_tokens=0,
            completion_tokens=0,
            total_tokens=0,
            usage_missing=False,
            latency_ms=dt_ms,
            api_latency_ms=0.0,
            cache_lookup_ms=0.0,
            estimated_cost_usd=0.0,
            pricing_source="oracle_lookup_no_api_call",
            pricing_date="",
            finish_reason="oracle_lookup",
            cache_hit=False,
        )


def _parse_retry_after(headers: Any) -> float | None:
    if headers is None:
        return None
    raw = headers.get("Retry-After") if hasattr(headers, "get") else None
    if raw is None:
        return None
    try:
        val = float(str(raw).strip())
        return max(0.0, val)
    except ValueError:
        return None


class OpenAICompatibleTranslator(BaseTranslator):
    """Genuine API-backed translator using an OpenAI-compatible endpoint."""

    provider_name = "openai_compatible"
    is_oracle = False

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str = "gpt-4o-mini",
        temperature: float = 0.0,
        timeout_s: float = 30.0,
        max_retries: int = 3,
        backoff_base_s: float = 1.0,
        backoff_max_s: float = 30.0,
        language_labels: dict[str, str] | None = None,
        prompt_template: str | None = None,
        pricing: ModelPricing | None = None,
    ) -> None:
        self.api_key = (
            api_key or os.getenv("TRANSLATION_API_KEY") or os.getenv("LLM_API_KEY")
        )
        if not self.api_key:
            raise ValueError(
                "No TRANSLATION_API_KEY or LLM_API_KEY found in environment."
            )
        if timeout_s <= 0:
            raise ValueError(f"timeout_s must be positive, got {timeout_s}")
        if max_retries < 0:
            raise ValueError(f"max_retries must be >= 0, got {max_retries}")

        self.base_url = (
            base_url or os.getenv("LLM_BASE_URL") or "https://api.openai.com/v1"
        ).rstrip("/")
        self.model = model
        self.temperature = float(temperature)
        self.timeout_s = float(timeout_s)
        self.max_retries = int(max_retries)
        self.backoff_base_s = float(backoff_base_s)
        self.backoff_max_s = float(backoff_max_s)
        self.language_labels = dict(DEFAULT_LANGUAGE_LABELS)
        if language_labels:
            self.language_labels.update(language_labels)
        self.prompt_template = prompt_template or DEFAULT_PROMPT_TEMPLATE
        self.pricing = pricing if pricing is not None else MODEL_PRICING_REGISTRY.get(model)
        self.provider_name = f"openai_compatible:{model}"

    def prompt_hash(self) -> str:
        payload = json.dumps(
            {
                "prompt_template": self.prompt_template,
                "language_labels": self.language_labels,
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

    def _build_prompt(self, text: str, source_lang: str, target_lang: str) -> str:
        source_label = self.language_labels.get(source_lang, source_lang)
        target_label = self.language_labels.get(target_lang, target_lang)
        return self.prompt_template.format(
            source_lang=source_lang,
            target_lang=target_lang,
            source_label=source_label,
            target_label=target_label,
            text=text,
        )

    def _compute_backoff(self, attempt: int, retry_after_s: float | None = None) -> float:
        exp_delay = min(self.backoff_max_s, self.backoff_base_s * (2**attempt))
        if retry_after_s is not None:
            return min(self.backoff_max_s, max(exp_delay, retry_after_s))
        return exp_delay

    def _request_once(self, req: urllib.request.Request) -> tuple[dict[str, Any], float]:
        t0 = time.perf_counter()
        with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
            raw_bytes = resp.read()
        dt_ms = (time.perf_counter() - t0) * 1000.0
        try:
            raw_text = raw_bytes.decode("utf-8")
            body = json.loads(raw_text)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise TranslationResponseError(
                f"Malformed JSON response from translation API: {exc}"
            ) from exc
        if not isinstance(body, dict):
            raise TranslationResponseError(
                f"Expected JSON object from translation API, got {type(body).__name__}."
            )
        return body, dt_ms

    @staticmethod
    def _parse_response(body: dict[str, Any]) -> tuple[str, str, int | None, int | None, int | None, bool]:
        if "error" in body and "choices" not in body:
            raise TranslationResponseError(f"API error payload: {body['error']}")

        choices = body.get("choices")
        if not isinstance(choices, list) or not choices:
            raise TranslationResponseError("API response missing non-empty 'choices' list.")

        first = choices[0]
        if not isinstance(first, dict):
            raise TranslationResponseError("API response choices[0] is not an object.")

        finish_reason = str(first.get("finish_reason") or "")
        message = first.get("message")
        if not isinstance(message, dict):
            raise TranslationResponseError("API response choices[0] missing 'message' object.")

        content = message.get("content")
        if not isinstance(content, str):
            raise TranslationResponseError(
                f"API response message.content must be a string, got {type(content).__name__}."
            )
        translated = content.strip()
        if not translated:
            raise TranslationResponseError("API response returned an empty translation.")

        usage = body.get("usage")
        if (
            isinstance(usage, dict)
            and usage.get("prompt_tokens") is not None
            and usage.get("completion_tokens") is not None
        ):
            prompt_tokens = int(usage["prompt_tokens"])
            completion_tokens = int(usage["completion_tokens"])
            total_tokens = (
                int(usage["total_tokens"])
                if usage.get("total_tokens") is not None
                else prompt_tokens + completion_tokens
            )
            usage_missing = False
        else:
            prompt_tokens = None
            completion_tokens = None
            total_tokens = None
            usage_missing = True

        return translated, finish_reason, prompt_tokens, completion_tokens, total_tokens, usage_missing

    def _calculate_cost(
        self,
        prompt_tokens: int | None,
        completion_tokens: int | None,
        usage_missing: bool,
    ) -> tuple[float | None, str, str]:
        if self.pricing is None:
            return None, "unmapped_model_pricing", ""
        if usage_missing or prompt_tokens is None or completion_tokens is None:
            return None, self.pricing.source, self.pricing.verified_date
        cost = (
            prompt_tokens * (self.pricing.input_per_1m_usd / 1_000_000.0)
            + completion_tokens * (self.pricing.output_per_1m_usd / 1_000_000.0)
        )
        return cost, self.pricing.source, self.pricing.verified_date

    def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str = "en",
        base_id: str | None = None,
    ) -> TranslationResult:
        p_hash = self.prompt_hash()
        if source_lang == target_lang:
            return _make_identity_result(
                text=text,
                source_lang=source_lang,
                target_lang=target_lang,
                provider=self.provider_name,
                model=self.model,
                prompt_hash=p_hash,
            )

        prompt = self._build_prompt(text, source_lang, target_lang)
        payload = {
            "model": self.model,
            "temperature": self.temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        encoded = json.dumps(payload).encode("utf-8")

        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            req = urllib.request.Request(
                f"{self.base_url}/chat/completions",
                data=encoded,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}",
                },
                method="POST",
            )
            try:
                body, dt_ms = self._request_once(req)
                (
                    translated,
                    finish_reason,
                    prompt_tokens,
                    completion_tokens,
                    total_tokens,
                    usage_missing,
                ) = self._parse_response(body)
                est_cost, pricing_source, pricing_date = self._calculate_cost(
                    prompt_tokens, completion_tokens, usage_missing
                )
                return TranslationResult(
                    source_text=text,
                    translated_text=translated,
                    source_lang=source_lang,
                    target_lang=target_lang,
                    provider=self.provider_name,
                    translation_mode="real_mt",
                    is_identity=False,
                    is_oracle=False,
                    model=self.model,
                    prompt_hash=p_hash,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=total_tokens,
                    usage_missing=usage_missing,
                    latency_ms=dt_ms,
                    api_latency_ms=dt_ms,
                    cache_lookup_ms=0.0,
                    estimated_cost_usd=est_cost,
                    pricing_source=pricing_source,
                    pricing_date=pricing_date,
                    finish_reason=finish_reason,
                    cache_hit=False,
                )
            except urllib.error.HTTPError as exc:
                last_exc = exc
                status = getattr(exc, "code", None)
                retryable = status == 429 or (status is not None and 500 <= status < 600)
                if not retryable or attempt >= self.max_retries:
                    raise TranslationAPIError(
                        f"Translation API HTTP {status} after {attempt + 1} attempt(s): {exc}"
                    ) from exc
                retry_after = _parse_retry_after(getattr(exc, "headers", None))
                time.sleep(self._compute_backoff(attempt, retry_after))
            except (
                urllib.error.URLError,
                TimeoutError,
                http.client.HTTPException,
                OSError,
            ) as exc:
                last_exc = exc
                if attempt >= self.max_retries:
                    raise TranslationAPIError(
                        f"Translation API network/timeout error after {attempt + 1} attempt(s): {exc}"
                    ) from exc
                time.sleep(self._compute_backoff(attempt))

        raise TranslationAPIError(f"Translation failed after retries: {last_exc}")


class CachedTranslator(BaseTranslator):
    """Disk-cached wrapper around any BaseTranslator with atomic persistence."""

    def __init__(
        self,
        inner: BaseTranslator,
        cache_path: Path = Path("data/processed/translation_cache.json"),
    ) -> None:
        self.inner = inner
        self.provider_name = inner.provider_name
        self.model = getattr(inner, "model", "")
        self.base_url = getattr(inner, "base_url", "")
        self.temperature = float(getattr(inner, "temperature", 0.0))
        self.is_oracle = inner.is_oracle
        self.cache_path = Path(cache_path)
        self._cache: dict[str, dict[str, Any]] = {}
        if self.cache_path.exists():
            with open(self.cache_path, encoding="utf-8") as f:
                self._cache = json.load(f)

    def _normalized_endpoint(self) -> str:
        return str(getattr(self.inner, "base_url", "") or "").strip().rstrip("/").lower()

    def _model_id(self) -> str:
        return str(getattr(self.inner, "model", "") or "")

    def prompt_hash(self) -> str:
        return self.inner.prompt_hash()

    def _temperature(self) -> float:
        return float(getattr(self.inner, "temperature", 0.0))

    def _make_key(self, text: str, source_lang: str, target_lang: str) -> str:
        payload = json.dumps(
            {
                "provider": self.provider_name,
                "model": self._model_id(),
                "endpoint": self._normalized_endpoint(),
                "source_lang": source_lang,
                "target_lang": target_lang,
                "prompt_hash": self.prompt_hash(),
                "temperature": self._temperature(),
                "text": text,
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _save_cache(self) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.cache_path.parent,
                prefix=f".{self.cache_path.name}.",
                suffix=".tmp",
                delete=False,
            ) as tmp_f:
                tmp_path = Path(tmp_f.name)
                json.dump(self._cache, tmp_f, ensure_ascii=False, indent=2)
                tmp_f.flush()
                os.fsync(tmp_f.fileno())
            os.replace(tmp_path, self.cache_path)
        except Exception:
            if tmp_path is not None and tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            raise

    def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str = "en",
        base_id: str | None = None,
    ) -> TranslationResult:
        if source_lang == target_lang:
            return _make_identity_result(
                text=text,
                source_lang=source_lang,
                target_lang=target_lang,
                provider=self.provider_name,
                model=self._model_id(),
                prompt_hash=self.prompt_hash(),
            )

        t_lookup0 = time.perf_counter()
        key = self._make_key(text, source_lang, target_lang)
        entry = self._cache.get(key)
        lookup_ms = (time.perf_counter() - t_lookup0) * 1000.0

        if entry is not None:
            api_latency = float(entry.get("api_latency_ms", 0.0))
            return TranslationResult(
                source_text=text,
                translated_text=entry["translated_text"],
                source_lang=source_lang,
                target_lang=target_lang,
                provider=self.provider_name,
                translation_mode=entry.get(
                    "translation_mode", "oracle_en" if self.is_oracle else "real_mt"
                ),
                is_identity=False,
                is_oracle=self.is_oracle,
                model=entry.get("model", self._model_id()),
                prompt_hash=entry.get("prompt_hash", self.prompt_hash()),
                prompt_tokens=entry.get("prompt_tokens"),
                completion_tokens=entry.get("completion_tokens"),
                total_tokens=entry.get("total_tokens"),
                usage_missing=bool(entry.get("usage_missing", False)),
                latency_ms=lookup_ms,
                api_latency_ms=api_latency,
                cache_lookup_ms=lookup_ms,
                estimated_cost_usd=entry.get("estimated_cost_usd"),
                pricing_source=entry.get("pricing_source", ""),
                pricing_date=entry.get("pricing_date", ""),
                finish_reason=entry.get("finish_reason", ""),
                cache_hit=True,
            )

        res = self.inner.translate(text, source_lang, target_lang, base_id=base_id)
        self._cache[key] = {
            "provider": self.provider_name,
            "model": res.model or self._model_id(),
            "endpoint": self._normalized_endpoint(),
            "source_lang": source_lang,
            "target_lang": target_lang,
            "prompt_hash": res.prompt_hash or self.prompt_hash(),
            "temperature": self._temperature(),
            "source_text": text,
            "translated_text": res.translated_text,
            "translation_mode": res.translation_mode,
            "is_oracle": res.is_oracle,
            "prompt_tokens": res.prompt_tokens,
            "completion_tokens": res.completion_tokens,
            "total_tokens": res.total_tokens,
            "usage_missing": res.usage_missing,
            "api_latency_ms": res.api_latency_ms,
            "estimated_cost_usd": res.estimated_cost_usd,
            "pricing_source": res.pricing_source,
            "pricing_date": res.pricing_date,
            "finish_reason": res.finish_reason,
            "created_utc": datetime.now(timezone.utc).isoformat(),
        }
        self._save_cache()
        return res
