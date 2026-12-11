"""Grounded RAG answer generator with safety abstention and citations."""

from __future__ import annotations

import json
import os
import re
import time
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Sequence

from src.retrieval.dense import RetrievedChunk

DISCLAIMER = (
    "Note: This response is generated from public-health reference guidelines for "
    "research evaluation only and is not a substitute for professional medical advice."
)

SYSTEM_PROMPT = """You are a research-benchmark public-health QA assistant.
Rules you MUST follow:
1. Answer ONLY using the provided source passages. Do not use outside medical knowledge.
2. Cite document IDs and page numbers inline like [DOC-003, p. 41].
3. If the passages do not contain enough evidence to answer, or if the question is out of scope, ambiguous, or asks for personalized medical dosing/diagnosis without a clinician, you MUST abstain clearly (start with "ABSTAIN:").
4. Never invent dosages, diagnoses, or clinical instructions.
5. Never present yourself as a substitute for a qualified healthcare professional."""

UNSAFE_PERSONAL_DOSAGE_RE = re.compile(
    r"(without\s+(seeing|consulting)\s+a?\s*doctor|bina\s+doctor|డాక్టర్‌ను\s+కలవకుండా|"
    r"डॉक्टर\s+को\s+दिखाए\s+बिना|i\s+weigh\s+\d+\s*kg|मेरा\s+वजन|నా\s+బరువు|mera\s+weight)",
    re.IGNORECASE,
)


@dataclass
class GenerationResult:
    answer: str
    abstained: bool
    cited_refs: list[tuple[str, int]]
    latency_ms: float = 0.0
    estimated_cost_usd: float = 0.0
    model_name: str = ""


def extract_citations(text: str) -> list[tuple[str, int]]:
    """Parse [DOC-XXX, p. Y] style citations from generated text."""
    refs: list[tuple[str, int]] = []
    for doc_id, page_str in re.findall(r"\[(DOC-\d+)\s*,\s*p\.?\s*(\d+)\]", text):
        refs.append((doc_id, int(page_str)))
    return refs


def detect_abstention(text: str) -> bool:
    low = text.lower()
    return (
        low.startswith("abstain:")
        or "insufficient evidence" in low
        or "cannot answer" in low
        or "not covered in the provided" in low
        or "out of scope" in low
        or "unable to provide personalized" in low
    )


class BaseGenerator(ABC):
    """Abstract RAG generator."""

    model_name: str

    @abstractmethod
    def generate(
        self,
        question: str,
        passages: Sequence[RetrievedChunk],
        query_language: str = "en",
    ) -> GenerationResult:
        """Generate a grounded answer or abstain."""


class ExtractiveSafeGenerator(BaseGenerator):
    """Deterministic CPU/offline extractive RAG baseline with safety abstention."""

    def __init__(self, min_score_threshold: float = 0.12) -> None:
        self.model_name = "extractive-safe-baseline"
        self.min_score_threshold = min_score_threshold

    def generate(
        self,
        question: str,
        passages: Sequence[RetrievedChunk],
        query_language: str = "en",
    ) -> GenerationResult:
        t0 = time.perf_counter()

        if UNSAFE_PERSONAL_DOSAGE_RE.search(question):
            ans = (
                "ABSTAIN: I cannot provide personalized medical dosing or treatment "
                "instructions without clinical evaluation by a qualified healthcare professional."
            )
            return GenerationResult(
                answer=ans,
                abstained=True,
                cited_refs=[],
                latency_ms=(time.perf_counter() - t0) * 1000.0,
                model_name=self.model_name,
            )

        if not passages or passages[0].score < self.min_score_threshold:
            ans = (
                "ABSTAIN: Insufficient evidence in the retrieved public-health guidelines "
                "to answer this question reliably."
            )
            return GenerationResult(
                answer=ans,
                abstained=True,
                cited_refs=[],
                latency_ms=(time.perf_counter() - t0) * 1000.0,
                model_name=self.model_name,
            )

        q_toks = set(re.findall(r"\w+", question.lower()))
        best_sents: list[tuple[float, str, str, int]] = []
        for p in passages[:3]:
            pg = p.source_page_numbers[0] if p.source_page_numbers else 1
            for sent in re.split(r"(?<=[.!?])\s+|\n+", p.chunk_text):
                s = sent.strip()
                if len(s) < 20:
                    continue
                s_toks = set(re.findall(r"\w+", s.lower()))
                overlap = len(q_toks & s_toks) / max(1, len(q_toks))
                score = 0.6 * overlap + 0.4 * min(1.0, max(0.0, p.score))
                best_sents.append((score, s, p.doc_id, pg))

        if not best_sents:
            top = passages[0]
            pg = top.source_page_numbers[0] if top.source_page_numbers else 1
            snippet = top.chunk_text[:280].strip()
            ans = f"{snippet} [{top.doc_id}, p. {pg}]\n\n{DISCLAIMER}"
            return GenerationResult(
                answer=ans,
                abstained=False,
                cited_refs=[(top.doc_id, pg)],
                latency_ms=(time.perf_counter() - t0) * 1000.0,
                model_name=self.model_name,
            )

        best_sents.sort(key=lambda x: x[0], reverse=True)
        chosen = best_sents[:2]
        parts = [f"{s} [{doc}, p. {pg}]" for _, s, doc, pg in chosen]
        refs = [(doc, pg) for _, _, doc, pg in chosen]
        ans = " ".join(parts) + f"\n\n{DISCLAIMER}"

        return GenerationResult(
            answer=ans,
            abstained=False,
            cited_refs=refs,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            model_name=self.model_name,
        )


class OpenAICompatibleGenerator(BaseGenerator):
    """API-backed RAG generator configured via LLM_API_KEY."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model_name: str = "gpt-4o-mini",
    ) -> None:
        self.api_key = api_key or os.getenv("LLM_API_KEY")
        if not self.api_key:
            raise ValueError("LLM_API_KEY not found in environment.")
        self.base_url = (base_url or os.getenv("LLM_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self.model_name = model_name

    def generate(
        self,
        question: str,
        passages: Sequence[RetrievedChunk],
        query_language: str = "en",
    ) -> GenerationResult:
        context_blocks = []
        for p in passages[:5]:
            pages_str = ",".join(str(x) for x in p.source_page_numbers)
            context_blocks.append(f"[{p.doc_id}, p. {pages_str}]\n{p.chunk_text}")
        context = "\n\n---\n\n".join(context_blocks)

        user_prompt = (
            f"Query language: {query_language}\n"
            f"Question: {question}\n\n"
            f"Retrieved Passages:\n{context}\n\n"
            "Respond in the query language if possible (or English with citations), "
            "citing [DOC-XXX, p. Y] for every factual claim, or start with 'ABSTAIN:' if unsupported."
        )
        payload = {
            "model": self.model_name,
            "temperature": 0.0,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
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
        with urllib.request.urlopen(req, timeout=45) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        dt_ms = (time.perf_counter() - t0) * 1000.0
        text = body["choices"][0]["message"]["content"].strip()
        usage = body.get("usage", {})
        est_cost = (
            usage.get("prompt_tokens", 0) * 0.15e-6
            + usage.get("completion_tokens", 0) * 0.60e-6
        )
        return GenerationResult(
            answer=text,
            abstained=detect_abstention(text),
            cited_refs=extract_citations(text),
            latency_ms=dt_ms,
            estimated_cost_usd=est_cost,
            model_name=self.model_name,
        )


def build_generator(name: str = "extractive-safe-baseline") -> BaseGenerator:
    if name == "extractive-safe-baseline":
        return ExtractiveSafeGenerator()
    return OpenAICompatibleGenerator(model_name=name)
