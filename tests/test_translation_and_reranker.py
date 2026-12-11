"""Unit tests for Phase 6 translation and Phase 7 reranking."""

from __future__ import annotations

from src.retrieval.dense import RetrievedChunk
from src.retrieval.reranker import LexicalOverlapReranker
from src.translation.translator import OracleEnglishTranslator


def test_oracle_translator() -> None:
    questions = [
        {"base_id": "IMM-001", "question_language": "en", "question": "Which vaccines at birth?"},
        {"base_id": "IMM-001", "question_language": "hi", "question": "जन्म के समय कौन से टीके?"},
    ]
    tr = OracleEnglishTranslator(questions)
    res_hi = tr.translate("जन्म के समय कौन से टीके?", "hi", "en", base_id="IMM-001")
    assert res_hi.translated_text == "Which vaccines at birth?"
    res_en = tr.translate("Which vaccines at birth?", "en", "en", base_id="IMM-001")
    assert res_en.translated_text == "Which vaccines at birth?"


def test_lexical_overlap_reranker_promotes_exact_match() -> None:
    c1 = RetrievedChunk("C1", "DOC-003", [10], "General cold chain overview.", 0.9, 1, {})
    c2 = RetrievedChunk("C2", "DOC-003", [107], "ILR temperature must stay +2°C to +8°C.", 0.7, 2, {})
    reranker = LexicalOverlapReranker(first_stage_weight=0.3)
    ranked = reranker.rerank("What temperature range should ILR maintain +2 to +8?", [c1, c2], top_k=2)
    assert ranked[0].chunk_id == "C2"
    assert ranked[0].rank == 1
