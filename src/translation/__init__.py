"""Translation abstractions for translate-then-retrieve experiments."""

from src.translation.translator import (
    BaseTranslator,
    OpenAICompatibleTranslator,
    OracleEnglishTranslator,
    TranslationResult,
)

__all__ = [
    "BaseTranslator",
    "OpenAICompatibleTranslator",
    "OracleEnglishTranslator",
    "TranslationResult",
]
