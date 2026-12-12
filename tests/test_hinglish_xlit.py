"""Unit tests for Stage 5.3B token-preserving Hinglish transliteration."""

from __future__ import annotations

from pathlib import Path

from scripts.run_stage5_3b_1_diagnose import (
    INDICXLIT_MIXED,
    protect_with_placeholders,
    restore_placeholders,
)
from scripts.run_stage5_3b_hinglish_indicxlit_pilot import select_hinglish_pilot
from src.translation.hinglish_xlit import transliterate_hinglish_with_preservation

ROOT_DIR = Path(__file__).resolve().parents[1]
FROZEN_SNAPSHOT_DIR = ROOT_DIR / "data" / "eval" / "snapshots" / "stage4-v3.1-20261211"


def test_hinglish_token_preservation_rules() -> None:
    called_tokens: list[str] = []

    def _mock_xlit(tok: str) -> str:
        called_tokens.append(tok)
        return f"<{tok}>"

    q_imm = "India ke Universal Immunization Programme (UIP) ke under birth ke time kaun-kaun se vaccines diye jaate hain?"
    r_imm = transliterate_hinglish_with_preservation(q_imm, _mock_xlit)
    assert "India" in r_imm.preserved_tokens
    assert "UIP" in r_imm.preserved_tokens
    assert "Universal" in r_imm.preserved_tokens
    assert "Immunization" in r_imm.preserved_tokens
    assert "Programme" in r_imm.preserved_tokens
    assert "vaccines" in r_imm.preserved_tokens
    assert "UIP" not in called_tokens
    assert "<kaun>-<kaun>" in r_imm.devanagari_text
    assert r_imm.original_text == q_imm

    q_drtb = "MDR/RR-TB ke 6-month (26-week) BPaLM regimen mein kaun si char dawaiyan hoti hain?"
    r_drtb = transliterate_hinglish_with_preservation(q_drtb, _mock_xlit)
    assert "MDR/RR-TB" in r_drtb.preserved_tokens
    assert "6-month" in r_drtb.preserved_tokens
    assert "26-week" in r_drtb.preserved_tokens
    assert "BPaLM" in r_drtb.preserved_tokens
    assert "regimen" in r_drtb.preserved_tokens
    assert "<dawaiyan>" in r_drtb.devanagari_text

    q_whoa = "WHO ke according 6-59 months ke children, pregnant women aur 15-49 saal ki women mein anaemia ki global prevalence kitni hai?"
    r_whoa = transliterate_hinglish_with_preservation(q_whoa, _mock_xlit)
    assert "WHO" in r_whoa.preserved_tokens
    assert "6-59" in r_whoa.preserved_tokens
    assert "15-49" in r_whoa.preserved_tokens
    assert "anaemia" in r_whoa.preserved_tokens
    assert "prevalence" in r_whoa.preserved_tokens
    assert "<saal>" in r_whoa.devanagari_text
    assert "<kitni>" in r_whoa.devanagari_text


def test_select_hinglish_pilot_reuses_exact_three_questions() -> None:
    qs, refs = select_hinglish_pilot(FROZEN_SNAPSHOT_DIR)
    assert [q["question_id"] for q in qs] == [
        "IMM-001-hinglish",
        "DRTB-001-hinglish",
        "WHOA-001-hinglish",
    ]
    assert set(refs.keys()) >= {"IMM-001", "DRTB-001", "WHOA-001"}


def test_condition_c_placeholder_roundtrip() -> None:
    protected, mapping = protect_with_placeholders(INDICXLIT_MIXED)
    assert "MDR/RR-TB" not in protected
    assert "6-month" not in protected
    assert "26-week" not in protected
    assert "BPaLM regimen" not in protected
    assert "में कौन सी चार दवाइयां होती हैं?" in protected

    simulated_en = "Which four drugs are in the XTERM0X XTERM1X (XTERM2X) XTERM3X?"
    restored = restore_placeholders(simulated_en, mapping)
    assert restored == "Which four drugs are in the MDR/RR-TB 6-month (26-week) BPaLM regimen?"
