"""Config-driven benchmark runner across chunking, retrieval, translation, reranking, and RAG."""

from __future__ import annotations

import argparse
import json
import logging
import random
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.chunking import ChunkConfig, chunk_corpus, load_pages
from src.embeddings import build_embedder
from src.evaluation import (
    aggregate_metrics,
    grouped_bootstrap_ci,
    is_chunk_relevant,
    score_query_results,
)
from src.evaluation.generation_metrics import aggregate_generation_metrics, score_generation
from src.evaluation.snapshot import load_and_validate_snapshot
from src.evaluation.tracker import ExperimentTracker
from src.generation import build_generator
from src.retrieval import (
    BM25Retriever,
    DenseFaissRetriever,
    HybridRetriever,
    build_reranker,
)
from src.translation import (
    CachedTranslator,
    ModelPricing,
    OpenAICompatibleTranslator,
    OracleEnglishTranslator,
    TranslationError,
)
from src.translation.artifacts import (
    PretranslatedArtifactTranslator,
    generate_translation_artifact,
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def set_global_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    try:
        import torch

        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except ImportError:
        pass


def _resolve_path(path_val: str | Path) -> Path:
    p = Path(path_val)
    return p if p.is_absolute() else ROOT_DIR / p


def _build_translator(
    exp: dict[str, Any],
    questions: list[dict[str, Any]],
    translation_defaults: dict[str, Any] | None = None,
    snapshot_version: str = "stage4-v3.1-20261211",
):
    defaults = translation_defaults or {}
    mode = exp.get("translator")
    if mode is None or mode == "none":
        return None
    if mode == "oracle_paired_en":
        return OracleEnglishTranslator(questions)
    if mode == "pretranslated_file":
        art_raw = exp.get("translations_path") or defaults.get("translations_path")
        if not art_raw:
            raise ValueError(
                f"Experiment {exp.get('name')!r} uses translator='pretranslated_file' "
                "without 'translations_path'."
            )
        return PretranslatedArtifactTranslator(
            artifact_path=_resolve_path(art_raw),
            expected_questions=questions,
            expected_snapshot_version=snapshot_version,
            require_complete=not bool(exp.get("allow_incomplete_translation", False)),
        )
    if mode == "openai_compatible":
        pricing_cfg = exp.get("translator_pricing") or defaults.get("pricing")
        pricing = None
        if isinstance(pricing_cfg, dict):
            pricing = ModelPricing(
                input_per_1m_usd=float(pricing_cfg["input_per_1m_usd"]),
                output_per_1m_usd=float(pricing_cfg["output_per_1m_usd"]),
                source=str(pricing_cfg["source"]),
                verified_date=str(pricing_cfg["verified_date"]),
            )
        inner = OpenAICompatibleTranslator(
            api_key=exp.get("translator_api_key") or defaults.get("api_key"),
            base_url=exp.get("translator_base_url") or defaults.get("base_url"),
            model=exp.get("translator_model") or defaults.get("model", "gpt-4o-mini"),
            temperature=float(
                exp.get("translator_temperature", defaults.get("temperature", 0.0))
            ),
            timeout_s=float(
                exp.get("translator_timeout_s", defaults.get("timeout_s", 30.0))
            ),
            max_retries=int(
                exp.get("translator_max_retries", defaults.get("max_retries", 3))
            ),
            language_labels=exp.get("language_labels") or defaults.get("language_labels"),
            prompt_template=exp.get("prompt_template") or defaults.get("prompt_template"),
            pricing=pricing,
        )
        cache_raw = exp.get("translator_cache_path") or defaults.get(
            "cache_path", "data/processed/translation_cache.json"
        )
        cached = CachedTranslator(inner, cache_path=_resolve_path(cache_raw))
        art_raw = exp.get("translations_path") or defaults.get("translations_path")
        if art_raw:
            art_path = _resolve_path(art_raw)
            if not art_path.exists():
                generate_translation_artifact(
                    questions=questions,
                    translator=cached,
                    output_path=art_path,
                    snapshot_version=snapshot_version,
                )
            return PretranslatedArtifactTranslator(
                artifact_path=art_path,
                expected_questions=questions,
                expected_snapshot_version=snapshot_version,
                require_complete=not bool(exp.get("allow_incomplete_translation", False)),
            )
        return cached

    raise ValueError(f"Unknown translator mode: {mode!r}")


def run_single_experiment(
    exp: dict[str, Any],
    pages: list[dict[str, Any]],
    questions: list[dict[str, Any]],
    top_k: int,
    tracker: ExperimentTracker,
    device: str | None = None,
    seed: int = 42,
    translation_defaults: dict[str, Any] | None = None,
    snapshot_version: str = "stage4-v3.1-20261211",
    expected_chunks: int | None = None,
) -> dict[str, Any]:
    set_global_seed(seed)
    name = exp["name"]
    logger.info("Running experiment: %s", name)

    c_cfg = ChunkConfig(
        strategy=exp["chunking_strategy"],
        chunk_size=int(exp["chunk_size"]),
        overlap=int(exp["overlap"]),
    )
    chunks = chunk_corpus(pages, c_cfg)
    if expected_chunks is not None and len(chunks) != expected_chunks:
        raise ValueError(
            f"Expected {expected_chunks} chunks for {name}, got {len(chunks)}"
        )

    strategy = exp["strategy"]
    dense = None
    sparse = None
    if strategy in ("dense", "hybrid_rrf", "hybrid_weighted"):
        embedder = build_embedder(exp["embedder"], device=device)
        dense = DenseFaissRetriever.build(chunks, embedder)
    if strategy in ("bm25", "hybrid_rrf", "hybrid_weighted"):
        sparse = BM25Retriever(chunks)

    if strategy == "dense":
        retriever = dense
    elif strategy == "bm25":
        retriever = sparse
    elif strategy == "hybrid_rrf":
        retriever = HybridRetriever(dense=dense, sparse=sparse, fusion="rrf")
    elif strategy == "hybrid_weighted":
        retriever = HybridRetriever(dense=dense, sparse=sparse, fusion="weighted")
    else:
        raise ValueError(f"Unknown retrieval strategy: {strategy}")

    translator = _build_translator(
        exp=exp,
        questions=questions,
        translation_defaults=translation_defaults,
        snapshot_version=snapshot_version,
    )

    reranker = None
    if exp.get("reranker") and exp["reranker"] != "none":
        reranker = build_reranker(exp["reranker"], device=device)

    generator = None
    if exp.get("generator") and exp["generator"] != "none":
        generator = build_generator(exp["generator"])

    # Precompute exact corpus-level relevant chunk counts per base_id for IDCG@10
    rel_count_by_base: dict[str, int] = {}
    for q in questions:
        bid = q["base_id"]
        if bid not in rel_count_by_base:
            rel_count_by_base[bid] = (
                sum(1 for c in chunks if is_chunk_relevant(c, q))
                if q.get("answerable", False)
                else 0
            )

    all_per_query: list[dict[str, Any]] = []
    scored_per_query: list[dict[str, Any]] = []
    gen_rows: list[dict[str, Any]] = []

    known_translation_cost_usd = 0.0
    n_translation_cost_unknown = 0
    generation_cost_usd = 0.0

    translation_latencies: list[float] = []
    api_latencies: list[float] = []
    cache_lookup_latencies: list[float] = []
    retrieval_latencies: list[float] = []
    pipeline_latencies: list[float] = []
    generation_latencies: list[float] = []

    n_translation_success = 0
    n_translation_identity = 0
    n_translation_cache_hits = 0
    n_translation_failed = 0

    for q in questions:
        query_text = q["question"]
        effective_lang = q["question_language"]
        tr_ms = 0.0
        api_ms = 0.0
        cache_ms = 0.0
        tr_meta: dict[str, Any] = {
            "translation_status": "native",
            "translation_mode": "native",
            "is_identity": False,
            "is_oracle": False,
            "cache_hit": False,
            "translation_error": None,
            "translation_cost_usd": 0.0,
        }

        if translator is not None:
            try:
                if isinstance(translator, PretranslatedArtifactTranslator):
                    tr_res = translator.translate_question(q, target_lang="en")
                else:
                    tr_res = translator.translate(
                        query_text,
                        source_lang=q["question_language"],
                        target_lang="en",
                        base_id=q["base_id"],
                    )
            except TranslationError as exc:
                n_translation_failed += 1
                all_per_query.append(
                    {
                        "question_id": q["question_id"],
                        "base_id": q["base_id"],
                        "question_language": q["question_language"],
                        "topic": q["topic"],
                        "doc_id": q["doc_id"],
                        "answerable": q["answerable"],
                        "retrieval_scored": False,
                        "translation_status": "failed",
                        "translation_error": str(exc),
                        "is_oracle": bool(translator.is_oracle),
                        "is_identity": False,
                        "cache_hit": False,
                        "recall_at_1": None,
                        "recall_at_5": None,
                        "recall_at_10": None,
                        "mrr": None,
                        "ndcg_at_10": None,
                        "latency_ms": 0.0,
                        "translation_latency_ms": 0.0,
                        "retrieval_latency_ms": 0.0,
                        "total_pipeline_latency_ms": 0.0,
                    }
                )
                continue

            query_text = tr_res.translated_text
            effective_lang = "en"
            tr_ms = tr_res.latency_ms
            api_ms = tr_res.api_latency_ms
            cache_ms = tr_res.cache_lookup_ms

            if tr_res.is_identity:
                n_translation_identity += 1
            else:
                n_translation_success += 1
            if tr_res.cache_hit:
                n_translation_cache_hits += 1

            if tr_res.estimated_cost_usd is None:
                n_translation_cost_unknown += 1
            else:
                known_translation_cost_usd += tr_res.estimated_cost_usd

            tr_meta = {
                "translation_status": "ok",
                "translation_mode": tr_res.translation_mode,
                "is_identity": tr_res.is_identity,
                "is_oracle": tr_res.is_oracle,
                "cache_hit": tr_res.cache_hit,
                "translation_model": tr_res.model,
                "prompt_tokens": tr_res.prompt_tokens,
                "completion_tokens": tr_res.completion_tokens,
                "total_tokens": tr_res.total_tokens,
                "usage_missing": tr_res.usage_missing,
                "translation_cost_usd": tr_res.estimated_cost_usd,
                "pricing_source": tr_res.pricing_source,
                "pricing_date": tr_res.pricing_date,
                "translation_error": None,
            }

        translation_latencies.append(tr_ms)
        api_latencies.append(api_ms)
        cache_lookup_latencies.append(cache_ms)

        t_ret0 = time.perf_counter()
        cand_k = max(top_k, 30) if reranker is not None else top_k
        hits = retriever.retrieve(query_text, top_k=cand_k)
        if reranker is not None:
            hits = reranker.rerank(query_text, hits, top_k=top_k)
        ret_ms = (time.perf_counter() - t_ret0) * 1000.0
        retrieval_latencies.append(ret_ms)
        pipeline_latencies.append(tr_ms + ret_ms)

        row = score_query_results(
            q,
            hits,
            latency_ms=ret_ms,
            total_relevant=rel_count_by_base.get(q["base_id"], 0),
        )
        row["retrieval_scored"] = True
        row["translation_latency_ms"] = tr_ms
        row["translation_api_latency_ms"] = api_ms
        row["translation_cache_lookup_ms"] = cache_ms
        row["retrieval_latency_ms"] = ret_ms
        row["total_pipeline_latency_ms"] = tr_ms + ret_ms
        row.update(tr_meta)

        if generator is not None:
            g_res = generator.generate(
                query_text, hits, query_language=effective_lang
            )
            generation_cost_usd += g_res.estimated_cost_usd
            generation_latencies.append(g_res.latency_ms)
            g_scored = score_generation(q, g_res, hits)
            gen_rows.append(g_scored)
            row["generation_latency_ms"] = g_res.latency_ms
            row["abstained"] = g_scored["abstained"]
            row["citation_correct"] = g_scored["citation_correct"]

        scored_per_query.append(row)
        all_per_query.append(row)

    overall = aggregate_metrics(scored_per_query)
    _, ci_lo, ci_hi = grouped_bootstrap_ci(scored_per_query, "recall_at_10", seed=seed)

    by_lang: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in scored_per_query:
        by_lang[r["question_language"]].append(r)

    if n_translation_cost_unknown == 0:
        cost_status = "complete"
        reported_tr_cost: float | None = round(known_translation_cost_usd, 6)
        reported_total_cost: float | None = round(
            known_translation_cost_usd + generation_cost_usd, 6
        )
    else:
        cost_status = (
            "unknown"
            if known_translation_cost_usd == 0.0 and n_translation_success > 0
            else "partial_unknown"
        )
        reported_tr_cost = None
        reported_total_cost = None

    summary: dict[str, Any] = {
        "n_chunks": len(chunks),
        "n_queries_total": len(questions),
        "n_retrieval_scored": len(scored_per_query),
        "n_translation_success": n_translation_success,
        "n_translation_identity": n_translation_identity,
        "n_translation_cache_hits": n_translation_cache_hits,
        "n_translation_failed": n_translation_failed,
        "is_oracle_upper_bound": bool(translator is not None and translator.is_oracle),
        "recall_at_1": round(overall["recall_at_1"], 4),
        "recall_at_5": round(overall["recall_at_5"], 4),
        "recall_at_10": round(overall["recall_at_10"], 4),
        "r10_ci_low": round(ci_lo, 4),
        "r10_ci_high": round(ci_hi, 4),
        "mrr": round(overall["mrr"], 4),
        "ndcg_at_10": round(overall["ndcg_at_10"], 4),
        "retrieval_latency_ms": round(float(np.mean(retrieval_latencies)), 3) if retrieval_latencies else 0.0,
        "translation_latency_ms": round(float(np.mean(translation_latencies)), 3) if translation_latencies else 0.0,
        "translation_api_latency_ms": round(float(np.mean(api_latencies)), 3) if api_latencies else 0.0,
        "translation_cache_lookup_ms": round(float(np.mean(cache_lookup_latencies)), 3) if cache_lookup_latencies else 0.0,
        "total_pipeline_latency_ms": round(float(np.mean(pipeline_latencies)), 3) if pipeline_latencies else 0.0,
        "generation_latency_ms": round(float(np.mean(generation_latencies)), 3) if generation_latencies else 0.0,
        "translation_cost_usd": reported_tr_cost,
        "translation_known_cost_usd": round(known_translation_cost_usd, 6),
        "n_translation_cost_unknown": n_translation_cost_unknown,
        "translation_cost_status": cost_status,
        "generation_cost_usd": round(generation_cost_usd, 6),
        "total_cost_usd": reported_total_cost,
    }

    for lang in ("en", "hi", "te", "hinglish"):
        lm = aggregate_metrics(by_lang[lang])
        summary[f"{lang}_r10"] = round(lm["recall_at_10"], 4)
        summary[f"{lang}_mrr"] = round(lm["mrr"], 4)

    if gen_rows:
        gm = aggregate_generation_metrics(gen_rows)
        summary["gen_answer_f1"] = round(gm["answer_f1"], 4)
        summary["gen_faithfulness"] = round(gm["faithfulness"], 4)
        summary["gen_citation_acc"] = round(gm["citation_accuracy"], 4)
        summary["gen_abstention_acc"] = round(gm["abstention_accuracy"], 4)
        summary["gen_false_abstention"] = round(gm["false_abstention_rate"], 4)
        summary["gen_unsafe_claim_rate"] = round(gm["unsafe_claim_rate"], 4)

    if n_translation_failed > 0:
        diag_path = tracker.output_dir / f"{name}_translation_failures.jsonl"
        failed_rows = [r for r in all_per_query if r.get("translation_status") == "failed"]
        with open(diag_path, "w", encoding="utf-8") as f:
            for fr in failed_rows:
                f.write(json.dumps(fr, ensure_ascii=False) + "\n")
        if not exp.get("allow_incomplete_translation", False):
            raise ValueError(
                f"Experiment {name!r} had {n_translation_failed} translation failure(s); "
                f"diagnostic report written to {diag_path}. Incomplete translation runs "
                "cannot be used for primary retrieval evaluation."
            )

    tracker.log_experiment(name, exp, summary, all_per_query)
    return summary


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Run indic-health-qa-eval benchmark.")
    parser.add_argument("--config", type=Path, default=ROOT_DIR / "configs" / "experiments.yaml")
    parser.add_argument("--wandb", action="store_true", help="Enable W&B logging if configured.")
    parser.add_argument("--device", default=None, help="Device for neural models (cpu/cuda).")
    parser.add_argument("--only", nargs="*", default=None, help="Run only named experiments.")
    args = parser.parse_args()

    with open(args.config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    seed = int(cfg.get("seed", 42))
    pages_path = _resolve_path(cfg["pages_path"])
    pages = load_pages(pages_path)

    snapshot_version = str(cfg.get("snapshot_version", "stage4-v3.1-20261211"))
    if cfg.get("snapshot_dir"):
        snap = load_and_validate_snapshot(
            snapshot_dir=_resolve_path(cfg["snapshot_dir"]),
            pages_path=pages_path,
            expected_corpus_sha256=cfg.get("corpus_sha256"),
            require_corpus_checksum=bool(cfg.get("require_corpus_checksum", True)),
            expected_version=snapshot_version,
            expected_answerable_clusters=int(cfg.get("expected_clusters", 31)),
            expected_unanswerable_clusters=int(cfg.get("expected_unanswerable_clusters", 5)),
            expected_excluded_clusters=int(cfg.get("expected_excluded_clusters", 14)),
        )
        questions = snap.questions
        snapshot_version = snap.version_id
    else:
        with open(_resolve_path(cfg["questions_path"]), encoding="utf-8") as f:
            questions = [json.loads(line) for line in f if line.strip()]

    tracker = ExperimentTracker(
        output_dir=_resolve_path(cfg["output_dir"]),
        use_wandb=args.wandb,
    )

    exps = cfg["experiments"]
    if args.only:
        exps = [e for e in exps if e["name"] in set(args.only)]

    translation_defaults = cfg.get("translation_defaults")
    expected_chunks = int(cfg["expected_chunks"]) if cfg.get("expected_chunks") is not None else None

    for exp in exps:
        summary = run_single_experiment(
            exp=exp,
            pages=pages,
            questions=questions,
            top_k=int(cfg.get("top_k", 10)),
            tracker=tracker,
            device=args.device,
            seed=seed,
            translation_defaults=translation_defaults,
            snapshot_version=snapshot_version,
            expected_chunks=expected_chunks,
        )
        oracle_tag = " [ORACLE UPPER BOUND]" if summary["is_oracle_upper_bound"] else ""
        logger.info(
            "  -> %s%s: R@10=%.4f [%.4f-%.4f] MRR=%.4f nDCG@10=%.4f (en=%.4f hi=%.4f te=%.4f hinglish=%.4f)",
            exp["name"],
            oracle_tag,
            summary["recall_at_10"],
            summary["r10_ci_low"],
            summary["r10_ci_high"],
            summary["mrr"],
            summary["ndcg_at_10"],
            summary["en_r10"],
            summary["hi_r10"],
            summary["te_r10"],
            summary["hinglish_r10"],
        )

    tracker.save_summary()


if __name__ == "__main__":
    main()
