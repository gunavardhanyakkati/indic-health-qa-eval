"""Token-preserving Roman-to-Devanagari transliteration helper for Hinglish (Stage 5.3B).

Preserves clinical acronyms, numerical values/ranges/durations, units, and
established English medical/named-entity tokens while transliterating Romanized
Hindi tokens via AI4Bharat IndicXlit.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

# Documented English medical & named-entity terms to preserve verbatim rather than
# blindly transliterating into phonetic Devanagari.
PRESERVED_MEDICAL_AND_ENTITY_TERMS: frozenset[str] = frozenset(
    {
        "india",
        "universal",
        "immunization",
        "programme",
        "vaccine",
        "vaccines",
        "regimen",
        "anaemia",
        "anemia",
        "prevalence",
        "global",
        "pregnant",
        "women",
        "children",
        "birth",
        "dose",
        "doses",
        "tuberculosis",
        "hepatitis",
        "tetanus",
        "refrigerator",
        "cold-chain",
    }
)

PRESERVED_UNITS: frozenset[str] = frozenset(
    {"mg", "mcg", "ml", "l", "g/dl", "kg", "month", "months", "week", "weeks", "year", "years"}
)

_TOKEN_RE = re.compile(r"(\s+)")
_WRAP_PUNCT_RE = re.compile(r"^([(\[\"'“‘]*)(.*?)([)\],.?!:;\"'”’]*)$")


@dataclass(frozen=True)
class HinglishTranslitResult:
    original_text: str
    devanagari_text: str
    preserved_tokens: tuple[str, ...]
    transliterated_tokens: tuple[tuple[str, str], ...]


def should_preserve_token(core: str) -> tuple[bool, str]:
    """Return (preserve, reason) for a stripped token."""
    if not core:
        return True, "empty"
    if any(ch.isdigit() for ch in core):
        return True, "numeric_or_range"
    # Acronyms / mixed-case clinical abbreviations (e.g. UIP, WHO, BPaLM, MDR/RR-TB)
    upper_count = sum(1 for ch in core if ch.isupper())
    if upper_count >= 2 or ("/" in core and upper_count >= 1):
        return True, "acronym_or_clinical_code"
    lowered = core.lower()
    if lowered in PRESERVED_UNITS:
        return True, "unit_or_duration"
    if lowered in PRESERVED_MEDICAL_AND_ENTITY_TERMS:
        return True, "medical_or_named_entity"
    return False, "transliterate"


def transliterate_hinglish_with_preservation(
    text: str,
    xlit_word_or_phrase_fn: Callable[[str], str],
) -> HinglishTranslitResult:
    """Transliterate Romanized Hindi tokens while preserving clinical/numeric tokens."""
    parts = _TOKEN_RE.split(text)
    out_parts: list[str] = []
    preserved: list[str] = []
    transliterated: list[tuple[str, str]] = []

    for part in parts:
        if not part or part.isspace():
            out_parts.append(part)
            continue

        m = _WRAP_PUNCT_RE.match(part)
        prefix, core, suffix = m.groups() if m else ("", part, "")

        # Handle hyphenated tokens like "6-month", "26-week", "kaun-kaun"
        preserve, _ = should_preserve_token(core)
        if preserve:
            preserved.append(core)
            out_parts.append(part)
            continue

        if "-" in core:
            sub_out: list[str] = []
            for sub in core.split("-"):
                sub_pres, _ = should_preserve_token(sub)
                if sub_pres:
                    preserved.append(sub)
                    sub_out.append(sub)
                else:
                    xlit_sub = xlit_word_or_phrase_fn(sub).strip()
                    transliterated.append((sub, xlit_sub))
                    sub_out.append(xlit_sub)
            out_parts.append(f"{prefix}{'-'.join(sub_out)}{suffix}")
        else:
            xlit_core = xlit_word_or_phrase_fn(core).strip()
            transliterated.append((core, xlit_core))
            out_parts.append(f"{prefix}{xlit_core}{suffix}")

    return HinglishTranslitResult(
        original_text=text,
        devanagari_text="".join(out_parts),
        preserved_tokens=tuple(preserved),
        transliterated_tokens=tuple(transliterated),
    )
