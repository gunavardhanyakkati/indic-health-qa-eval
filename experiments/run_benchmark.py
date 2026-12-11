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
    OpenAICompatibleTranslator,
    OracleEnglishTranslator,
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


def run_single_experiment(
    exp: dict[str, Any],
    pages: list[dict[str, Any]],
    questions: list[dict[str, Any]],
    top_k: int,
    tracker: ExperimentTracker,
    device: str | None = None,
    seed: int = 42,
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

    translator = None
    if exp.get("translator") == "oracle_paired_en":
        translator = OracleEnglishTranslator(questions)
    elif exp.get("translator") == "openai_compatible":
        translator = CachedTranslator(OpenAICompatibleTranslator())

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

    per_query: list[dict[str, Any]] = []
    gen_rows: list[dict[str, Any]] = []
    translation_cost_usd = 0.0
    generation_cost_usd = 0.0
    translation_latencies: list[float] = []
    retrieval_latencies: list[float] = []
    generation_latencies: list[float] = []

    for q in questions:
        query_text = q["question"]
        effective_lang = q["question_language"]
        tr_ms = 0.0
        if translator is not None:
            tr_res = translator.translate(
                query_text,
                source_lang=q["question_language"],
                target_lang="en",
                base_id=q["base_id"],
            )
            query_text = tr_res.translated_text
            effective_lang = "en"
            tr_ms = tr_res.latency_ms
            translation_cost_usd += tr_res.estimated_cost_usd
        translation_latencies.append(tr_ms)

        t_ret0 = time.perf_counter()
        cand_k = max(top_k, 30) if reranker is not None else top_k
        hits = retriever.retrieve(query_text, top_k=cand_k)
        if reranker is not None:
            hits = reranker.rerank(query_text, hits, top_k=top_k)
        ret_ms = (time.perf_counter() - t_ret0) * 1000.0
        retrieval_latencies.append(ret_ms)

        row = score_query_results(
            q,
            hits,
            latency_ms=ret_ms,
            total_relevant=rel_count_by_base.get(q["base_id"], 0),
        )
        row["translation_latency_ms"] = tr_ms
        row["retrieval_latency_ms"] = ret_ms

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

        per_query.append(row)

    overall = aggregate_metrics(per_query)
    _, ci_lo, ci_hi = grouped_bootstrap_ci(per_query, "recall_at_10", seed=seed)

    by_lang: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in per_query:
        by_lang[r["question_language"]].append(r)

    summary: dict[str, Any] = {
        "n_chunks": len(chunks),
        "is_oracle_upper_bound": bool(translator is not None and translator.is_oracle),
        "recall_at_1": round(overall["recall_at_1"], 4),
        "recall_at_5": round(overall["recall_at_5"], 4),
        "recall_at_10": round(overall["recall_at_10"], 4),
        "r10_ci_low": round(ci_lo, 4),
        "r10_ci_high": round(ci_hi, 4),
        "mrr": round(overall["mrr"], 4),
        "ndcg_at_10": round(overall["ndcg_at_10"], 4),
        "retrieval_latency_ms": round(float(np.mean(retrieval_latencies)), 3),
        "translation_latency_ms": round(float(np.mean(translation_latencies)), 3),
        "generation_latency_ms": round(float(np.mean(generation_latencies)), 3) if generation_latencies else 0.0,
        "translation_cost_usd": round(translation_cost_usd, 6),
        "generation_cost_usd": round(generation_cost_usd, 6),
        "total_cost_usd": round(translation_cost_usd + generation_cost_usd, 6),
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

    tracker.log_experiment(name, exp, summary, per_query)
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
    pages = load_pages(ROOT_DIR / cfg["pages_path"])
    with open(ROOT_DIR / cfg["questions_path"], encoding="utf-8") as f:
        questions = [json.loads(line) for line in f if line.strip()]

    tracker = ExperimentTracker(
        output_dir=ROOT_DIR / cfg["output_dir"],
        use_wandb=args.wandb,
    )

    exps = cfg["experiments"]
    if args.only:
        exps = [e for e in exps if e["name"] in set(args.only)]

    for exp in exps:
        summary = run_single_experiment(
            exp=exp,
            pages=pages,
            questions=questions,
            top_k=int(cfg.get("top_k", 10)),
            tracker=tracker,
            device=args.device,
            seed=seed,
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
