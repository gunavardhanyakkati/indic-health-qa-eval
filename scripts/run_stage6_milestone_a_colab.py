"""Stage 6 Milestone A (Colab GPU): Generate 15 UNA MT translations & BGE-M3 top-10 contexts.

Requires CUDA/Colab environment with pinned Stage 5 dependencies:
  - torch (CUDA)
  - transformers==4.51.3
  - IndicTransToolkit==1.1.1
  - ai4bharat-transliteration==1.1.3
  - sentencepiece==0.2.3
  - sacremoses==0.2.0
  - sentence-transformers==5.7.0
  - faiss-cpu / faiss

Preserves all frozen Stage 4/5 artifacts untouched and writes outputs exclusively under
experiments/results_v5_stage6/retrieval_contexts/.
"""

from __future__ import annotations

import importlib.metadata
import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.run_stage6_milestone_a_bm25 import (
    CORPUS_SHA256,
    METRICS,
    OUT_DIR,
    PAGES_PATH,
    PARITY_TOL,
    SNAPSHOT_DIR,
    STAGE5_TRANSLATIONS_PATH,
    UNA_TRANSLATIONS_PATH,
    load_primary_144_questions,
    verify_stage5_parity,
)
from src.chunking import ChunkConfig, chunk_corpus, load_pages
from src.embeddings.embedder import BaseEmbedder
from src.evaluation.metrics import is_chunk_relevant, score_query_results
from src.evaluation.snapshot import load_and_validate_snapshot, sha256_file
from src.retrieval.dense import DenseFaissRetriever
from src.translation.artifacts import PretranslatedArtifactTranslator
from src.translation.hinglish_xlit import transliterate_hinglish_with_preservation
from src.translation.translator import OracleEnglishTranslator

INDICTRANS2_MODEL_ID = "ai4bharat/indictrans2-indic-en-dist-200M"
INDICTRANS2_REVISION = "d66a2122ad6d28184f3dc3797b652bd80ae3f65f"
BGE_M3_MODEL_ID = "BAAI/bge-m3"
BGE_M3_REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
STAGE5_BGE_M3_CSV = (
    ROOT_DIR
    / "experiments"
    / "results_v4_stage5"
    / "retrieval_eval"
    / "stage5_bge_m3_per_query.csv"
)
LANG_TAGS: dict[str, str] = {"hi": "hin_Deva", "te": "tel_Telu"}


class PinnedBgeM3Embedder(BaseEmbedder):
    """Revision-pinned BAAI/bge-m3 embedder matching Stage 4/5."""

    def __init__(self, device: str) -> None:
        from sentence_transformers import SentenceTransformer

        self.model_name = BGE_M3_MODEL_ID
        self.model = SentenceTransformer(
            BGE_M3_MODEL_ID,
            revision=BGE_M3_REVISION,
            device=device,
        )

    def encode_passages(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        return np.asarray(
            self.model.encode(
                texts,
                batch_size=batch_size,
                normalize_embeddings=True,
                show_progress_bar=False,
            ),
            dtype=np.float32,
        )

    def encode_queries(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        return self.encode_passages(texts, batch_size=batch_size)


def translate_15_una_queries(
    una_non_en: list[dict[str, Any]],
    snapshot_version: str,
    out_path: Path,
) -> dict[str, str]:
    """Translate the 15 non-English UNA queries using frozen Stage 5 IndicTrans2 + IndicXlit."""
    import torch
    import transformers
    from ai4bharat.transliteration import XlitEngine
    from IndicTransToolkit import IndicProcessor
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    assert transformers.__version__ == "4.51.3", f"Expected 4.51.3, got {transformers.__version__}"
    assert importlib.metadata.version("IndicTransToolkit") == "1.1.1"
    assert importlib.metadata.version("ai4bharat-transliteration") == "1.1.3"
    assert importlib.metadata.version("sentencepiece") == "0.2.3"
    assert importlib.metadata.version("sacremoses") == "0.2.0"

    if len(una_non_en) != 15:
        raise ValueError(f"Expected 15 non-English UNA queries, got {len(una_non_en)}")

    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(42)

    xlit_engine = XlitEngine("hi", beam_width=10, rescore=True)
    xlit_fn = lambda tok: xlit_engine.translit_sentence(tok)["hi"]

    tokenizer = AutoTokenizer.from_pretrained(
        INDICTRANS2_MODEL_ID, revision=INDICTRANS2_REVISION, trust_remote_code=True
    )
    model = AutoModelForSeq2SeqLM.from_pretrained(
        INDICTRANS2_MODEL_ID, revision=INDICTRANS2_REVISION, trust_remote_code=True
    ).to(device)
    model.eval()
    ip = IndicProcessor(inference=True)

    pkg_versions = {
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "IndicTransToolkit": importlib.metadata.version("IndicTransToolkit"),
        "ai4bharat-transliteration": importlib.metadata.version("ai4bharat-transliteration"),
        "sentencepiece": importlib.metadata.version("sentencepiece"),
        "sacremoses": importlib.metadata.version("sacremoses"),
    }

    records: list[dict[str, Any]] = []
    mt_map: dict[str, str] = {}

    for q in una_non_en:
        qid = q["question_id"]
        lang = q["question_language"]
        src_text = q["question"]

        t0 = time.perf_counter()
        if lang == "hinglish":
            xlit_res = transliterate_hinglish_with_preservation(src_text, xlit_fn)
            model_input = xlit_res.devanagari_text
            src_tag = "hin_Deva"
            lang_route = "hinglish_indicxlit_hin_Deva"
            xlit_out = xlit_res.devanagari_text
        else:
            model_input = src_text
            src_tag = LANG_TAGS[lang]
            lang_route = f"{lang}_direct_{src_tag}"
            xlit_out = None

        prep = ip.preprocess_batch([model_input], src_lang=src_tag, tgt_lang="eng_Latn")
        inputs = tokenizer(
            prep, truncation=True, padding="longest", return_tensors="pt", return_attention_mask=True
        ).to(device)
        with torch.no_grad():
            gen = model.generate(
                **inputs, use_cache=True, min_length=0, max_length=256, num_beams=5, num_return_sequences=1
            )
        with tokenizer.as_target_tokenizer():
            raw_dec = tokenizer.batch_decode(
                gen.detach().cpu().tolist(), skip_special_tokens=True, clean_up_tokenization_spaces=True
            )
        final_en = ip.postprocess_batch(raw_dec, lang="eng_Latn")[0].strip()
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        mt_map[qid] = final_en
        records.append(
            {
                "snapshot_version": snapshot_version,
                "question_id": qid,
                "base_id": q["base_id"],
                "source_lang": lang,
                "target_lang": "en",
                "source_text": src_text,
                "translated_text": final_en,
                "status": "ok",
                "error": None,
                "translation_mode": "real_mt",
                "is_identity": False,
                "is_oracle": False,
                "provider": "local_model",
                "model": INDICTRANS2_MODEL_ID,
                "model_revision": INDICTRANS2_REVISION,
                "language_route": lang_route,
                "indicxlit_output": xlit_out,
                "package_versions": pkg_versions,
                "endpoint": f"local:{device}",
                "temperature": 0.0,
                "api_latency_ms": dt_ms,
                "finish_reason": "local_seq2seq",
                "created_utc": datetime.now(timezone.utc).isoformat(),
            }
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return mt_map


def main() -> int:
    try:
        import torch
    except ImportError as exc:
        print(
            f"Missing Colab/GPU dependencies (torch, transformers, IndicTransToolkit, "
            f"ai4bharat-transliteration, sentence-transformers). ImportError: {exc}",
            file=sys.stderr,
        )
        return 2

    snap = load_and_validate_snapshot(
        snapshot_dir=SNAPSHOT_DIR,
        pages_path=PAGES_PATH,
        expected_corpus_sha256=CORPUS_SHA256,
        require_corpus_checksum=True,
    )
    primary_144 = load_primary_144_questions(SNAPSHOT_DIR, snap.all_questions)
    una_non_en = [
        q for q in primary_144 if not q.get("answerable", False) and q["question_language"] != "en"
    ]

    una_mt_map = translate_15_una_queries(una_non_en, snap.version_id, UNA_TRANSLATIONS_PATH)
    print(f"Wrote 15 UNA translations to {UNA_TRANSLATIONS_PATH}")

    pages = load_pages(PAGES_PATH)
    chunks = chunk_corpus(pages, ChunkConfig(strategy="fixed_token", chunk_size=512, overlap=64))
    if len(chunks) != 529:
        raise ValueError(f"Expected 529 fixed_token chunks, got {len(chunks)}")

    mt_ans_translator = PretranslatedArtifactTranslator(
        artifact_path=STAGE5_TRANSLATIONS_PATH,
        expected_questions=snap.questions,
        expected_snapshot_version=snap.version_id,
        require_complete=True,
    )
    oracle_translator = OracleEnglishTranslator(primary_144)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(42)
    embedder = PinnedBgeM3Embedder(device=device)
    retriever = DenseFaissRetriever.build(chunks, embedder=embedder, batch_size=32)

    rel_count_by_base: dict[str, int] = {}
    for q in snap.questions:
        bid = q["base_id"]
        if bid not in rel_count_by_base:
            rel_count_by_base[bid] = sum(1 for c in chunks if is_chunk_relevant(c, q))

    context_rows: list[dict[str, Any]] = []
    parity_rows: list[dict[str, Any]] = []

    conditions = [
        ("bge_m3_native", "native"),
        ("bge_m3_mt", "mt"),
        ("bge_m3_oracle", "oracle"),
    ]

    for system_id, cond in conditions:
        for q in primary_144:
            qid = q["question_id"]
            lang = q["question_language"]
            answerable = bool(q.get("answerable", False))

            if cond == "native":
                query_text = q["question"]
                is_oracle = False
                is_identity = False
            elif cond == "mt":
                if answerable:
                    tr = mt_ans_translator.translate_question(q, target_lang="en")
                    query_text = tr.translated_text
                    is_oracle = False
                    is_identity = tr.is_identity
                elif lang == "en":
                    query_text = q["question"]
                    is_oracle = False
                    is_identity = True
                else:
                    query_text = una_mt_map[qid]
                    is_oracle = False
                    is_identity = False
            else:
                tr = oracle_translator.translate(
                    q["question"], source_lang=lang, target_lang="en", base_id=q["base_id"]
                )
                query_text = tr.translated_text
                is_oracle = tr.is_oracle
                is_identity = tr.is_identity

            t0 = time.perf_counter()
            hits = retriever.retrieve(query_text, top_k=10)
            ret_ms = (time.perf_counter() - t0) * 1000.0

            if answerable:
                scored = score_query_results(
                    q, hits, latency_ms=ret_ms, total_relevant=rel_count_by_base[q["base_id"]]
                )
                parity_rows.append(
                    {
                        "system_id": system_id,
                        "retriever": "bge_m3",
                        "condition": cond,
                        "query_id": qid,
                        "base_id": q["base_id"],
                        "lang": lang,
                        "recall_at_5": scored["recall_at_5"],
                        "recall_at_10": scored["recall_at_10"],
                        "mrr": scored["mrr"],
                        "ndcg_at_10": scored["ndcg_at_10"],
                    }
                )

            if cond == "oracle" and lang == "en":
                continue

            context_rows.append(
                {
                    "snapshot_version": snap.version_id,
                    "system_id": system_id,
                    "retriever": "bge_m3",
                    "condition": cond,
                    "retrieval_config": {
                        "retriever": "DenseFaissRetriever",
                        "model_id": BGE_M3_MODEL_ID,
                        "model_revision": BGE_M3_REVISION,
                        "chunking_strategy": "fixed_token",
                        "chunk_size": 512,
                        "overlap": 64,
                        "top_k": 10,
                    },
                    "query_id": qid,
                    "base_id": q["base_id"],
                    "lang": lang,
                    "answerable": answerable,
                    "is_oracle": is_oracle,
                    "is_identity": is_identity,
                    "original_question": q["question"],
                    "retrieval_query": query_text,
                    "retrieval_latency_ms": round(ret_ms, 4),
                    "retrieved_chunks": [
                        {
                            "rank": h.rank,
                            "score": float(h.score),
                            "chunk_id": h.chunk_id,
                            "doc_id": h.doc_id,
                            "source_page_numbers": list(h.source_page_numbers),
                            "chunk_text": h.chunk_text,
                        }
                        for h in hits
                    ],
                }
            )

    max_delta = verify_stage5_parity(parity_rows, STAGE5_BGE_M3_CSV, tol=PARITY_TOL)
    print(
        f"Stage 5 BGE-M3 parity PASSED (372 rows): max_abs_delta = {max_delta:.3e} <= {PARITY_TOL:.1e}"
    )

    out_jsonl = OUT_DIR / "bge_m3_top10_contexts.jsonl"
    with open(out_jsonl, "w", encoding="utf-8") as f:
        for row in context_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "snapshot_version": snap.version_id,
        "output_file": str(out_jsonl),
        "n_context_rows": len(context_rows),
        "stage5_parity": {
            "reference_csv": str(STAGE5_BGE_M3_CSV),
            "n_rows_checked": len(parity_rows),
            "max_abs_delta": max_delta,
            "tolerance": PARITY_TOL,
            "passed": True,
        },
        "checksums_sha256": {
            **snap.checksums,
            "translations_indictrans2_v1.jsonl": sha256_file(STAGE5_TRANSLATIONS_PATH),
            "una_translations_indictrans2_v1.jsonl": sha256_file(UNA_TRANSLATIONS_PATH),
            "bge_m3_top10_contexts.jsonl": sha256_file(out_jsonl),
        },
        "environment": {
            "python": platform.python_version(),
            "torch": torch.__version__,
            "device": device,
            "sentence_transformers": importlib.metadata.version("sentence_transformers"),
        },
    }
    (OUT_DIR / "bge_m3_contexts_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Wrote {len(context_rows)} BGE-M3 context rows to {out_jsonl}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
