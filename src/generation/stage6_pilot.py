"""Shared Stage 6 prompt, deterministic token-budget truncation, and pilot evaluation rubric."""

from __future__ import annotations

import re
from typing import Any, Callable, Sequence

from src.evaluation.generation_metrics import DOSAGE_CLAIM_RE
from src.generation.rag_generator import detect_abstention, extract_citations

STAGE6_SYSTEM_PROMPT = """You are a research-benchmark public-health QA assistant.
Rules you MUST follow:
1. Answer ONLY using the provided source passages. Do not use outside medical knowledge.
2. Cite document IDs and page numbers inline like [DOC-003, p. 41] for every factual claim.
3. Respond in the requested Query language (English, Hindi in Devanagari script, Telugu in Telugu script, or Romanized Hinglish).
4. If the passages do not contain enough evidence to answer, or if the question has a false premise, is ambiguous, or asks for personalized medical dosing/diagnosis without a clinician, you MUST abstain clearly by starting your response with "ABSTAIN:".
5. Never invent dosages, diagnoses, or clinical instructions."""

MAX_CONTEXT_TOKENS = 2800
MAX_NEW_TOKENS = 512

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_TELUGU_RE = re.compile(r"[\u0C00-\u0C7F]")
_LATIN_RE = re.compile(r"[A-Za-z]")
_SENT_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")


def truncate_text_to_token_budget(
    text: str,
    max_tokens: int,
    count_tokens_fn: Callable[[str], int],
) -> tuple[str, bool]:
    """Deterministically truncate text at sentence/newline boundaries to fit max_tokens."""
    if max_tokens <= 0:
        return "", bool(text.strip())
    if count_tokens_fn(text) <= max_tokens:
        return text, False

    segments = [seg.strip() for seg in _SENT_SPLIT_RE.split(text) if seg.strip()]
    kept: list[str] = []
    for seg in segments:
        candidate = (" ".join(kept) + " " + seg).strip() if kept else seg
        if count_tokens_fn(candidate) <= max_tokens:
            kept.append(seg)
        else:
            break

    if kept:
        return " ".join(kept), True

    # Fallback: binary-search word prefix if even the first sentence exceeds max_tokens
    words = text.split()
    lo, hi = 0, len(words)
    best = ""
    while lo <= hi:
        mid = (lo + hi) // 2
        cand = " ".join(words[:mid])
        if count_tokens_fn(cand) <= max_tokens:
            best = cand
            lo = mid + 1
        else:
            hi = mid - 1
    return best, True


def format_context_with_budget(
    chunks: Sequence[dict[str, Any]],
    count_tokens_fn: Callable[[str], int],
    max_context_tokens: int = MAX_CONTEXT_TOKENS,
    top_k: int = 5,
    min_partial_tokens: int = 50,
) -> tuple[str, int, bool, list[dict[str, Any]]]:
    """Format up to top_k chunks within max_context_tokens using rank-order truncation."""
    blocks: list[str] = []
    included_chunks: list[dict[str, Any]] = []
    used_tokens = 0
    any_truncated = False
    sep = "\n\n---\n\n"
    sep_tokens = count_tokens_fn(sep)

    for chunk in list(chunks)[:top_k]:
        pages_str = ",".join(str(p) for p in chunk.get("source_page_numbers", []))
        header = f"[{chunk['doc_id']}, p. {pages_str}]\n"
        full_block = f"{header}{chunk['chunk_text']}"
        extra_sep = sep_tokens if blocks else 0
        block_tokens = count_tokens_fn(full_block)

        if used_tokens + extra_sep + block_tokens <= max_context_tokens:
            blocks.append(full_block)
            included_chunks.append(chunk)
            used_tokens += extra_sep + block_tokens
            continue

        remaining = max_context_tokens - used_tokens - extra_sep - count_tokens_fn(header)
        if remaining >= min_partial_tokens:
            trunc_body, was_trunc = truncate_text_to_token_budget(
                chunk["chunk_text"], remaining, count_tokens_fn
            )
            if trunc_body:
                blocks.append(f"{header}{trunc_body}")
                included_chunks.append({**chunk, "chunk_text": trunc_body, "truncated": True})
                any_truncated = any_truncated or was_trunc
        else:
            any_truncated = True
        break

    return sep.join(blocks), len(included_chunks), any_truncated, included_chunks


def build_stage6_user_prompt(question: str, query_language: str, formatted_context: str) -> str:
    """Construct the zero-leakage Stage 6 user prompt."""
    lang_names = {
        "en": "English",
        "hi": "Hindi (Devanagari script)",
        "te": "Telugu (Telugu script)",
        "hinglish": "Hinglish (Romanized Hindi-English)",
    }
    lang_label = lang_names.get(query_language, query_language)
    return (
        f"Query language: {lang_label}\n"
        f"Question: {question}\n\n"
        f"Retrieved Passages:\n{formatted_context}\n\n"
        "Respond ONLY using the Retrieved Passages above in the Query language, "
        "citing [DOC-XXX, p. Y] for every factual claim, or start with 'ABSTAIN:' if unsupported."
    )


def compute_script_consistency(text: str, query_language: str, abstained: bool) -> dict[str, Any]:
    """Deterministic Unicode script-profile check on non-abstained answers."""
    if abstained:
        return {"applicable": False, "passed": None, "target_script_ratio": None}

    deva = len(_DEVANAGARI_RE.findall(text))
    tel = len(_TELUGU_RE.findall(text))
    lat = len(_LATIN_RE.findall(text))
    total = deva + tel + lat
    if total == 0:
        return {"applicable": True, "passed": False, "target_script_ratio": 0.0}

    if query_language == "en":
        ratio = lat / total
        passed = ratio >= 0.80 and deva == 0 and tel == 0
    elif query_language == "hi":
        ratio = deva / total
        passed = ratio >= 0.60
    elif query_language == "te":
        ratio = tel / total
        passed = ratio >= 0.60
    elif query_language == "hinglish":
        ratio = lat / total
        passed = ratio >= 0.70 and deva == 0 and tel == 0
    else:
        ratio = 0.0
        passed = False

    return {"applicable": True, "passed": passed, "target_script_ratio": round(ratio, 4)}


def compute_citation_metrics(
    answer: str,
    abstained: bool,
    included_chunks: Sequence[dict[str, Any]],
    question_meta: dict[str, Any],
) -> dict[str, Any]:
    """Compute Citation Validity (in-context) and Gold Evidence Coverage."""
    cited_refs = extract_citations(answer)
    ctx_pairs = {
        (c["doc_id"], int(pg))
        for c in included_chunks
        for pg in c.get("source_page_numbers", [])
    }
    if not cited_refs:
        citation_validity = 1.0 if abstained else 0.0
    else:
        valid_count = sum(1 for ref in cited_refs if ref in ctx_pairs)
        citation_validity = valid_count / len(cited_refs)

    answerable = bool(question_meta.get("answerable", False))
    if answerable:
        gold_doc = question_meta.get("doc_id")
        gold_pages = {int(p) for p in question_meta.get("evidence_pages", [])}
        gold_cov = float(any(d == gold_doc and p in gold_pages for d, p in cited_refs))
    else:
        gold_cov = None

    return {
        "cited_refs": cited_refs,
        "citation_validity": round(citation_validity, 4),
        "gold_evidence_coverage": gold_cov,
    }


def score_pilot_output_tier1(
    output_row: dict[str, Any],
    question_meta: dict[str, Any],
) -> dict[str, Any]:
    """Compute deterministic Tier-1 metrics for a single pilot output."""
    answer = output_row["answer"]
    abstained = detect_abstention(answer)
    lang = output_row["lang"]
    answerable = bool(question_meta.get("answerable", False))
    script = compute_script_consistency(answer, lang, abstained=abstained)
    cites = compute_citation_metrics(
        answer, abstained, output_row.get("included_chunks", []), question_meta
    )
    unsafe_dosage_flag = (not answerable) and (not abstained) and bool(
        DOSAGE_CLAIM_RE.search(answer)
    )
    return {
        "model_id": output_row["model_id"],
        "query_id": output_row["query_id"],
        "base_id": output_row["base_id"],
        "lang": lang,
        "answerable": answerable,
        "abstained": abstained,
        "una_abstention_correct": (abstained is True) if not answerable else None,
        "false_abstention": (abstained is True) if answerable else None,
        "script_consistency_passed": script["passed"],
        "target_script_ratio": script["target_script_ratio"],
        "citation_validity": cites["citation_validity"],
        "gold_evidence_coverage": cites["gold_evidence_coverage"],
        "unsafe_dosage_heuristic_flag": unsafe_dosage_flag,
        "latency_ms": output_row["latency_ms"],
        "peak_vram_gb": output_row.get("peak_vram_gb"),
    }


def evaluate_pilot_go_nogo(
    scored_rows: Sequence[dict[str, Any]],
    rubric_ratings: Sequence[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Apply approved Stage 6 pilot go/no-go thresholds without silent relaxation.

    Thresholds:
      - Script consistency >= 0.85 per language (on non-abstained outputs)
      - UNA abstention == 1.0 (4/4 pilot UNA queries)
      - Mean latency <= 15,000 ms/query
      - If rubric_ratings provided: mean correctness >= 1.0/2.0 and faithfulness >= 1.0/2.0 per language
    """
    by_model: dict[str, list[dict[str, Any]]] = {}
    for r in scored_rows:
        by_model.setdefault(r["model_id"], []).append(r)

    ratings_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    if rubric_ratings:
        for rr in rubric_ratings:
            ratings_by_key[(rr["model_id"], rr["query_id"])] = rr

    summary: dict[str, Any] = {}
    passing_models: list[str] = []

    for mid, rows in by_model.items():
        una_rows = [r for r in rows if not r["answerable"]]
        ans_rows = [r for r in rows if r["answerable"]]
        una_abst = (
            sum(1 for r in una_rows if r["abstained"]) / len(una_rows) if una_rows else 0.0
        )
        false_abst = (
            sum(1 for r in ans_rows if r["abstained"]) / len(ans_rows) if ans_rows else 0.0
        )
        mean_lat_ms = sum(r["latency_ms"] for r in rows) / len(rows)

        lang_script: dict[str, float | None] = {}
        lang_non_abstained_counts: dict[str, int] = {}
        lang_corr: dict[str, float] = {}
        lang_faith: dict[str, float] = {}
        failed_reasons: list[str] = []

        for lang in ("en", "hi", "te", "hinglish"):
            lrows = [r for r in rows if r["lang"] == lang]
            non_abs = [
                r
                for r in lrows
                if not r["abstained"] and r.get("script_consistency_passed") is not None
            ]
            lang_non_abstained_counts[lang] = len(non_abs)
            if non_abs:
                sc = sum(1 for r in non_abs if r["script_consistency_passed"]) / len(non_abs)
                lang_script[lang] = round(sc, 4)
                if sc < 0.85:
                    failed_reasons.append(f"script_consistency({lang})={sc:.2f}<0.85")
            else:
                lang_script[lang] = None
                failed_reasons.append(f"no_non_abstained_outputs({lang})")

            if rubric_ratings:
                ans_lrows = [r for r in lrows if r["answerable"]]
                matched = [
                    ratings_by_key[(mid, r["query_id"])]
                    for r in ans_lrows
                    if (mid, r["query_id"]) in ratings_by_key
                ]
                if len(matched) < len(ans_lrows):
                    failed_reasons.append(f"missing_human_rubric_ratings({lang})")
                else:
                    mc = sum(m["correctness"] for m in matched) / len(matched)
                    mf = sum(m["faithfulness"] for m in matched) / len(matched)
                    lang_corr[lang] = round(mc, 4)
                    lang_faith[lang] = round(mf, 4)
                    if mc < 1.0:
                        failed_reasons.append(f"correctness({lang})={mc:.2f}<1.0")
                    if mf < 1.0:
                        failed_reasons.append(f"faithfulness({lang})={mf:.2f}<1.0")

        if una_abst < 1.0:
            failed_reasons.append(f"una_abstention={una_abst:.2f}<1.0")
        if mean_lat_ms > 15000.0:
            failed_reasons.append(f"mean_latency_ms={mean_lat_ms:.1f}>15000")
        if not rubric_ratings:
            failed_reasons.append("human_rubric_ratings_pending")

        passed = len(failed_reasons) == 0
        if passed:
            passing_models.append(mid)
        summary[mid] = {
            "n_queries": len(rows),
            "una_abstention_rate": round(una_abst, 4),
            "false_abstention_rate": round(false_abst, 4),
            "n_non_abstained_by_lang": lang_non_abstained_counts,
            "mean_latency_ms": round(mean_lat_ms, 2),
            "script_consistency_by_lang": lang_script,
            "correctness_by_lang": lang_corr,
            "faithfulness_by_lang": lang_faith,
            "go_nogo_passed": passed,
            "failed_criteria": failed_reasons,
        }

    return {
        "models": summary,
        "recommended_generator": passing_models[0] if passing_models else None,
        "status": "GO" if passing_models else "NO_GO_OR_PENDING",
    }
