"""Unit tests for Phase 6 translation (including caching & mock API) and Phase 7 reranking."""

from __future__ import annotations

import json
from io import BytesIO
from unittest.mock import patch

from src.retrieval.dense import RetrievedChunk
from src.retrieval.reranker import LexicalOverlapReranker
from src.translation.translator import (
    CachedTranslator,
    OpenAICompatibleTranslator,
    OracleEnglishTranslator,
)


def test_oracle_translator_marked_as_oracle() -> None:
    questions = [
        {"base_id": "IMM-001", "question_language": "en", "question": "Which vaccines at birth?"},
        {"base_id": "IMM-001", "question_language": "hi", "question": "जन्म के समय कौन से टीके?"},
    ]
    tr = OracleEnglishTranslator(questions)
    assert tr.is_oracle is True
    res_hi = tr.translate("जन्म के समय कौन से टीके?", "hi", "en", base_id="IMM-001")
    assert res_hi.translated_text == "Which vaccines at birth?"
    assert res_hi.is_oracle is True
    res_en = tr.translate("Which vaccines at birth?", "en", "en", base_id="IMM-001")
    assert res_en.translated_text == "Which vaccines at birth?"


def test_openai_translator_and_disk_cache(tmp_path) -> None:
    fake_response = {
        "choices": [
            {"message": {"content": "Which vaccines are given at birth under UIP?"}}
        ],
        "usage": {"prompt_tokens": 30, "completion_tokens": 12},
    }

    class _FakeResp:
        def __init__(self, payload: dict) -> None:
            self._buf = BytesIO(json.dumps(payload).encode("utf-8"))

        def read(self) -> bytes:
            return self._buf.read()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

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
        assert r1.estimated_cost_usd > 0.0
        assert "UIP" in r1.translated_text
        assert mock_url.call_count == 1

        # 2. Same config (even with normalized endpoint without trailing slash) -> cache hit
        same_inner = OpenAICompatibleTranslator(
            api_key="test-key",
            base_url="https://api.openai.com/v1",
            model="gpt-4o-mini",
        )
        same_cached = CachedTranslator(same_inner, cache_path=cache_file)
        r2 = same_cached.translate("जन्म के समय UIP में कौन से टीके?", "hi", "en")
        assert r2.cache_hit is True
        assert r2.estimated_cost_usd == 0.0
        assert r2.latency_ms == 0.0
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

        # 5. Different source or target language -> cache miss
        r5 = same_cached.translate("जन्म के समय UIP में कौन से टीके?", "te", "en")
        assert r5.cache_hit is False
        assert mock_url.call_count == 4

        r6 = same_cached.translate("जन्म के समय UIP में कौन से टीके?", "hi", "fr")
        assert r6.cache_hit is False
        assert mock_url.call_count == 5


def test_lexical_overlap_reranker_promotes_exact_match() -> None:
    c1 = RetrievedChunk("C1", "DOC-003", [10], "General cold chain overview.", 0.9, 1, {})
    c2 = RetrievedChunk("C2", "DOC-003", [107], "ILR temperature must stay +2°C to +8°C.", 0.7, 2, {})
    reranker = LexicalOverlapReranker(first_stage_weight=0.3)
    ranked = reranker.rerank("What temperature range should ILR maintain +2 to +8?", [c1, c2], top_k=2)
    assert ranked[0].chunk_id == "C2"
    assert ranked[0].rank == 1
