"""Unit tests for Stage 5.1 translation infrastructure (mocked API) and reranking."""

from __future__ import annotations

import json
import urllib.error
from email.message import Message
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import pytest

from src.retrieval.dense import RetrievedChunk
from src.retrieval.reranker import LexicalOverlapReranker
from src.translation.translator import (
    CachedTranslator,
    ModelPricing,
    OpenAICompatibleTranslator,
    OracleEnglishTranslator,
    TranslationAPIError,
    TranslationResponseError,
)


class _FakeResp:
    def __init__(self, payload: dict | str | bytes) -> None:
        if isinstance(payload, bytes):
            raw = payload
        elif isinstance(payload, str):
            raw = payload.encode("utf-8")
        else:
            raw = json.dumps(payload).encode("utf-8")
        self._buf = BytesIO(raw)

    def read(self) -> bytes:
        return self._buf.read()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _make_http_error(code: int, retry_after: str | None = None) -> urllib.error.HTTPError:
    headers = Message()
    if retry_after is not None:
        headers["Retry-After"] = retry_after
    return urllib.error.HTTPError(
        url="https://api.openai.com/v1/chat/completions",
        code=code,
        msg=f"HTTP {code}",
        hdrs=headers,
        fp=BytesIO(b"{}"),
    )


def test_oracle_translator_modes_and_validation() -> None:
    questions = [
        {"base_id": "IMM-001", "question_language": "en", "question": "Which vaccines at birth?"},
        {"base_id": "IMM-001", "question_language": "hi", "question": "जन्म के समय कौन से टीके?"},
    ]
    tr = OracleEnglishTranslator(questions)
    assert tr.is_oracle is True

    res_hi = tr.translate("जन्म के समय कौन से टीके?", "hi", "en", base_id="IMM-001")
    assert res_hi.translated_text == "Which vaccines at birth?"
    assert res_hi.translation_mode == "oracle_en"
    assert res_hi.is_oracle is True
    assert res_hi.is_identity is False
    assert res_hi.estimated_cost_usd == 0.0

    # Identity mode (en -> en) must stay distinct from oracle lookup
    res_en = tr.translate("Which vaccines at birth?", "en", "en", base_id="IMM-001")
    assert res_en.translated_text == "Which vaccines at birth?"
    assert res_en.translation_mode == "identity"
    assert res_en.is_identity is True
    assert res_en.is_oracle is False

    # Reject missing or unknown base_id
    with pytest.raises(ValueError, match="requires base_id"):
        tr.translate("जन्म के समय कौन से टीके?", "hi", "en", base_id=None)
    with pytest.raises(KeyError, match="missing paired English"):
        tr.translate("जन्म के समय कौन से टीके?", "hi", "en", base_id="IMM-999")

    # Reject duplicate English base_ids
    dup_questions = [
        {"base_id": "IMM-001", "question_language": "en", "question": "Q1"},
        {"base_id": "IMM-001", "question_language": "en", "question": "Q1 duplicate"},
    ]
    with pytest.raises(ValueError, match="Duplicate English"):
        OracleEnglishTranslator(dup_questions)


def test_identity_translation_not_marked_as_cache_hit(tmp_path: Path) -> None:
    inner = OpenAICompatibleTranslator(api_key="test-key", model="gpt-4o-mini")
    cached = CachedTranslator(inner, cache_path=tmp_path / "cache.json")

    with patch("urllib.request.urlopen") as mock_url:
        res = cached.translate("Which vaccines at birth?", "en", "en")
        assert mock_url.call_count == 0
        assert res.translated_text == "Which vaccines at birth?"
        assert res.translation_mode == "identity"
        assert res.is_identity is True
        assert res.is_oracle is False
        assert res.cache_hit is False
        assert res.estimated_cost_usd == 0.0
        assert res.api_latency_ms == 0.0


def test_openai_translator_cache_hit_miss_and_invalidation(tmp_path: Path) -> None:
    fake_response = {
        "choices": [
            {
                "message": {"content": "Which vaccines are given at birth under UIP?"},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 30, "completion_tokens": 12, "total_tokens": 42},
    }

    cache_file = tmp_path / "tcache.json"
    inner = OpenAICompatibleTranslator(
        api_key="test-key",
        base_url="https://api.openai.com/v1/",
        model="gpt-4o-mini",
    )
    cached = CachedTranslator(inner, cache_path=cache_file)

    with patch(
        "urllib.request.urlopen",
        side_effect=lambda *a, **kw: _FakeResp(fake_response),
    ) as mock_url:
        # 1. Initial call misses cache
        r1 = cached.translate("जन्म के समय UIP में कौन से टीके?", "hi", "en")
        assert r1.cache_hit is False
        assert r1.is_oracle is False
        assert r1.is_identity is False
        assert r1.translation_mode == "real_mt"
        assert r1.prompt_tokens == 30
        assert r1.completion_tokens == 12
        assert r1.total_tokens == 42
        assert r1.usage_missing is False
        assert r1.estimated_cost_usd == pytest.approx(30 * 0.15e-6 + 12 * 0.60e-6)
        assert r1.pricing_source == "https://openai.com/api/pricing/"
        assert r1.pricing_date == "2026-12-11"
        assert r1.finish_reason == "stop"
        assert r1.api_latency_ms >= 0.0
        assert "UIP" in r1.translated_text
        assert mock_url.call_count == 1

        # 2. Same config (normalized endpoint without trailing slash) -> cache hit preserving API metadata
        same_inner = OpenAICompatibleTranslator(
            api_key="test-key",
            base_url="https://api.openai.com/v1",
            model="gpt-4o-mini",
        )
        same_cached = CachedTranslator(same_inner, cache_path=cache_file)
        r2 = same_cached.translate("जन्म के समय UIP में कौन से टीके?", "hi", "en")
        assert r2.cache_hit is True
        assert r2.is_identity is False
        assert r2.cache_lookup_ms >= 0.0
        assert r2.api_latency_ms == pytest.approx(r1.api_latency_ms)
        assert r2.prompt_tokens == 30
        assert r2.completion_tokens == 12
        assert r2.total_tokens == 42
        assert r2.estimated_cost_usd == pytest.approx(r1.estimated_cost_usd)
        assert r2.pricing_source == r1.pricing_source
        assert r2.pricing_date == r1.pricing_date
        assert r2.translated_text == r1.translated_text
        assert mock_url.call_count == 1

        # 3. Different model -> cache miss
        diff_model = CachedTranslator(
            OpenAICompatibleTranslator(
                api_key="test-key",
                base_url="https://api.openai.com/v1",
                model="gpt-4.1-mini",
            ),
            cache_path=cache_file,
        )
        r3 = diff_model.translate("जन्म के समय UIP में कौन से टीके?", "hi", "en")
        assert r3.cache_hit is False
        assert mock_url.call_count == 2

        # 4. Different endpoint -> cache miss
        diff_endpoint = CachedTranslator(
            OpenAICompatibleTranslator(
                api_key="test-key",
                base_url="https://custom-proxy.example.com/v1",
                model="gpt-4o-mini",
            ),
            cache_path=cache_file,
        )
        r4 = diff_endpoint.translate("जन्म के समय UIP में कौन से टीके?", "hi", "en")
        assert r4.cache_hit is False
        assert mock_url.call_count == 3

        # 5. Different prompt template -> cache miss
        diff_prompt = CachedTranslator(
            OpenAICompatibleTranslator(
                api_key="test-key",
                base_url="https://api.openai.com/v1",
                model="gpt-4o-mini",
                prompt_template="Translate {source_label} to {target_label}: {text}",
            ),
            cache_path=cache_file,
        )
        r5 = diff_prompt.translate("जन्म के समय UIP में कौन से टीके?", "hi", "en")
        assert r5.cache_hit is False
        assert mock_url.call_count == 4

        # 6. Different temperature -> cache miss
        diff_temp = CachedTranslator(
            OpenAICompatibleTranslator(
                api_key="test-key",
                base_url="https://api.openai.com/v1",
                model="gpt-4o-mini",
                temperature=0.2,
            ),
            cache_path=cache_file,
        )
        r6 = diff_temp.translate("जन्म के समय UIP में कौन से टीके?", "hi", "en")
        assert r6.cache_hit is False
        assert mock_url.call_count == 5

        # 7. Different source or target language -> cache miss
        r7 = same_cached.translate("जन्म के समय UIP में कौन से टीके?", "te", "en")
        assert r7.cache_hit is False
        assert mock_url.call_count == 6


def test_language_labels_and_custom_pricing(tmp_path: Path) -> None:
    captured_payloads: list[dict] = []

    def _fake_urlopen(req, timeout=None):
        captured_payloads.append(json.loads(req.data.decode("utf-8")))
        return _FakeResp(
            {
                "choices": [{"message": {"content": "Which vaccines are given at birth?"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 50, "completion_tokens": 10},
            }
        )

    # Unmapped model -> unknown pricing (None, never 0.0), tokens still kept
    tr_unknown = OpenAICompatibleTranslator(api_key="k", model="custom-unmapped-model")
    with patch("urllib.request.urlopen", side_effect=_fake_urlopen):
        res = tr_unknown.translate("Birth ke time kaun se vaccines?", "hinglish", "en")
    assert "Hinglish (Romanized Hindi-English code-mixed)" in captured_payloads[0]["messages"][0]["content"]
    assert res.prompt_tokens == 50
    assert res.completion_tokens == 10
    assert res.total_tokens == 60
    assert res.estimated_cost_usd is None
    assert res.pricing_source == "unmapped_model_pricing"

    # Custom pricing metadata
    tr_custom = OpenAICompatibleTranslator(
        api_key="k",
        model="custom-model",
        pricing=ModelPricing(1.0, 2.0, "https://example.com/pricing", "2026-12-11"),
    )
    with patch("urllib.request.urlopen", side_effect=_fake_urlopen):
        res_c = tr_custom.translate("Birth ke time kaun se vaccines?", "hinglish", "en")
    assert res_c.estimated_cost_usd == pytest.approx(50 * 1e-6 + 10 * 2e-6)
    assert res_c.pricing_source == "https://example.com/pricing"
    assert res_c.pricing_date == "2026-12-11"


def test_http_429_retry_after_and_5xx_and_network_failures() -> None:
    tr = OpenAICompatibleTranslator(
        api_key="test-key",
        model="gpt-4o-mini",
        max_retries=2,
        backoff_base_s=1.0,
        backoff_max_s=10.0,
    )

    # 429 with Retry-After=3 followed by 503 then success
    calls = [0]

    def _flaky(*args, **kwargs):
        calls[0] += 1
        if calls[0] == 1:
            raise _make_http_error(429, retry_after="3")
        if calls[0] == 2:
            raise _make_http_error(503)
        return _FakeResp(
            {
                "choices": [{"message": {"content": "Translated question"}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            }
        )

    with patch("urllib.request.urlopen", side_effect=_flaky), patch("time.sleep") as mock_sleep:
        res = tr.translate("सवाल", "hi", "en")
    assert res.translated_text == "Translated question"
    assert mock_sleep.call_args_list[0].args[0] == 3.0
    assert mock_sleep.call_args_list[1].args[0] == 2.0

    # Persistent 500 exhausts retries
    with patch("urllib.request.urlopen", side_effect=_make_http_error(500)), patch("time.sleep"):
        with pytest.raises(TranslationAPIError, match="HTTP 500"):
            tr.translate("सवाल", "hi", "en")

    # Persistent network failure (URLError / TimeoutError) exhausts retries
    with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("conn refused")), patch("time.sleep"):
        with pytest.raises(TranslationAPIError, match="network/timeout"):
            tr.translate("सवाल", "hi", "en")


@pytest.mark.parametrize(
    "payload",
    [
        "{not valid json",
        {"choices": []},
        {"choices": [{"message": {"content": None}}]},
        {"choices": [{"message": {"content": "   "}}]},
    ],
)
def test_malformed_or_empty_api_responses_rejected(payload) -> None:
    tr = OpenAICompatibleTranslator(api_key="test-key", model="gpt-4o-mini", max_retries=0)
    with patch("urllib.request.urlopen", return_value=_FakeResp(payload)):
        with pytest.raises(TranslationResponseError):
            tr.translate("सवाल", "hi", "en")


def test_missing_usage_sets_none_cost_not_zero() -> None:
    tr = OpenAICompatibleTranslator(api_key="test-key", model="gpt-4o-mini")
    payload = {"choices": [{"message": {"content": "Translated question"}}]}
    with patch("urllib.request.urlopen", return_value=_FakeResp(payload)):
        res = tr.translate("सवाल", "hi", "en")
    assert res.usage_missing is True
    assert res.prompt_tokens is None
    assert res.completion_tokens is None
    assert res.total_tokens is None
    assert res.estimated_cost_usd is None


def test_atomic_cache_persistence(tmp_path: Path) -> None:
    cache_file = tmp_path / "atomic_cache.json"
    inner = OpenAICompatibleTranslator(api_key="test-key", model="gpt-4o-mini")
    cached = CachedTranslator(inner, cache_path=cache_file)

    with patch(
        "urllib.request.urlopen",
        return_value=_FakeResp(
            {
                "choices": [{"message": {"content": "Translated Q1"}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            }
        ),
    ):
        cached.translate("Q1", "hi", "en")

    assert cache_file.exists()
    leftover_tmps = [p for p in tmp_path.iterdir() if p.suffix == ".tmp"]
    assert leftover_tmps == []
    original_content = cache_file.read_text(encoding="utf-8")

    # Simulate os.replace failure -> existing cache file must remain intact and no .tmp left
    with patch(
        "urllib.request.urlopen",
        return_value=_FakeResp(
            {
                "choices": [{"message": {"content": "Translated Q2"}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            }
        ),
    ), patch("os.replace", side_effect=OSError("disk full")):
        with pytest.raises(OSError, match="disk full"):
            cached.translate("Q2", "hi", "en")

    assert cache_file.read_text(encoding="utf-8") == original_content
    assert [p for p in tmp_path.iterdir() if p.suffix == ".tmp"] == []


def test_lexical_overlap_reranker_promotes_exact_match() -> None:
    c1 = RetrievedChunk("C1", "DOC-003", [10], "General cold chain overview.", 0.9, 1, {})
    c2 = RetrievedChunk("C2", "DOC-003", [107], "ILR temperature must stay +2°C to +8°C.", 0.7, 2, {})
    reranker = LexicalOverlapReranker(first_stage_weight=0.3)
    ranked = reranker.rerank("What temperature range should ILR maintain +2 to +8?", [c1, c2], top_k=2)
    assert ranked[0].chunk_id == "C2"
    assert ranked[0].rank == 1
