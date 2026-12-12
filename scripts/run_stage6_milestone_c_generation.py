"""Stage 6 Milestone C (Colab GPU): Resumable 4-bit generation for 612 unique calls.

Uses pinned google/gemma-2-9b-it@11c9b309abf73637e4b6f9a3fa1e92e615547819 in 4-bit NF4,
identical prompt, decoding settings, and 2,800-token context budget from Milestone B.
Saves every output immediately and joins into 684 condition rows on completion.
"""

from __future__ import annotations

import importlib.metadata
import json
import os
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.prepare_stage6_milestone_c_matrix import (
    DECODING_PARAMS,
    GEN_DIR,
    MODEL_ID,
    MODEL_REVISION,
    QUANTIZATION,
)
from src.evaluation.snapshot import sha256_file
from src.generation.rag_generator import detect_abstention, extract_citations
from src.generation.stage6_pilot import (
    MAX_CONTEXT_TOKENS,
    MAX_NEW_TOKENS,
    STAGE6_SYSTEM_PROMPT,
    build_stage6_user_prompt,
    format_context_with_budget,
)

COND_MATRIX_PATH = GEN_DIR / "stage6_condition_matrix.jsonl"
UNIQUE_INPUTS_PATH = GEN_DIR / "stage6_unique_call_inputs.jsonl"
MATRIX_MANIFEST_PATH = GEN_DIR / "stage6_matrix_manifest.json"
UNIQUE_OUT_PATH = GEN_DIR / "stage6_unique_generations.jsonl"
COND_OUT_PATH = GEN_DIR / "stage6_condition_generations.jsonl"
FINAL_MANIFEST_PATH = GEN_DIR / "stage6_generation_manifest.json"


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def main() -> int:
    try:
        import torch
        import transformers
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    except ImportError as exc:
        print(
            f"Missing GPU/transformers dependencies (run in Colab GPU). ImportError: {exc}",
            file=sys.stderr,
        )
        return 2

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU is required for 4-bit Milestone C generation.")

    cond_rows = _load_jsonl(COND_MATRIX_PATH)
    uniq_inputs = _load_jsonl(UNIQUE_INPUTS_PATH)
    matrix_manifest = json.loads(MATRIX_MANIFEST_PATH.read_text(encoding="utf-8"))

    expected_unique = matrix_manifest["counts"]["unique_generation_calls"]
    if len(cond_rows) != 684 or len(uniq_inputs) != expected_unique:
        raise RuntimeError(
            f"Run scripts/prepare_stage6_milestone_c_matrix.py first (expected 684 / {expected_unique})."
        )

    existing_unique = {r["generation_cache_key"]: r for r in _load_jsonl(UNIQUE_OUT_PATH)}
    pending = [u for u in uniq_inputs if u["generation_cache_key"] not in existing_unique]
    print(
        f"Milestone C: {len(existing_unique)}/{expected_unique} unique calls already cached; {len(pending)} remaining."
    )

    gpu_name = torch.cuda.get_device_name(0)
    if pending:
        torch.manual_seed(42)
        torch.cuda.manual_seed_all(42)
        torch.cuda.reset_peak_memory_stats()

        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True,
        )
        tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, revision=MODEL_REVISION)
        model = AutoModelForCausalLM.from_pretrained(
            MODEL_ID,
            revision=MODEL_REVISION,
            quantization_config=bnb_config,
            device_map="auto",
        )
        model.eval()
        actual_rev = getattr(model.config, "_commit_hash", None) or MODEL_REVISION
        if actual_rev != MODEL_REVISION:
            raise RuntimeError(f"Revision mismatch: {actual_rev} != {MODEL_REVISION}")

        def _count_tokens(txt: str) -> int:
            return len(tokenizer.encode(txt, add_special_tokens=False))

        with open(UNIQUE_OUT_PATH, "a", encoding="utf-8") as fout:
            for idx, item in enumerate(pending, start=1):
                key = item["generation_cache_key"]
                formatted_ctx, n_chunks, truncated, included_chunks = format_context_with_budget(
                    item["top5_chunks"],
                    count_tokens_fn=_count_tokens,
                    max_context_tokens=MAX_CONTEXT_TOKENS,
                    top_k=5,
                )
                user_prompt = build_stage6_user_prompt(
                    question=item["question"],
                    query_language=item["lang"],
                    formatted_context=formatted_ctx,
                )
                messages = [{"role": "user", "content": f"{STAGE6_SYSTEM_PROMPT}\n\n{user_prompt}"}]
                prompt_text = tokenizer.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=True
                )
                inputs = tokenizer(prompt_text, return_tensors="pt").to(model.device)
                prompt_tokens = int(inputs["input_ids"].shape[1])

                t0 = time.perf_counter()
                with torch.no_grad():
                    gen_ids = model.generate(
                        **inputs,
                        do_sample=False,
                        max_new_tokens=MAX_NEW_TOKENS,
                        pad_token_id=tokenizer.eos_token_id,
                    )
                latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                new_tokens = gen_ids[0][prompt_tokens:]
                answer = tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
                peak_vram_gb = round(torch.cuda.max_memory_allocated() / (1024**3), 3)

                rec = {
                    "generation_cache_key": key,
                    "model_id": MODEL_ID,
                    "model_revision": MODEL_REVISION,
                    "quantization": QUANTIZATION,
                    "retriever": item["retriever"],
                    "query_id": item["query_id"],
                    "base_id": item["base_id"],
                    "lang": item["lang"],
                    "n_chunks_included": n_chunks,
                    "context_truncated": truncated,
                    "included_chunk_ids": [c["chunk_id"] for c in included_chunks],
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": int(len(new_tokens)),
                    "latency_ms": latency_ms,
                    "peak_vram_gb": peak_vram_gb,
                    "abstained": detect_abstention(answer),
                    "cited_refs": extract_citations(answer),
                    "answer": answer,
                    "status": "ok",
                    "created_utc": datetime.now(timezone.utc).isoformat(),
                }
                fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fout.flush()
                os.fsync(fout.fileno())
                existing_unique[key] = rec
                if idx % 25 == 0 or idx == len(pending):
                    print(f"[{idx}/{len(pending)}] {item['query_id']} ({latency_ms:.0f} ms)")

    if len(existing_unique) != expected_unique:
        raise RuntimeError(f"Expected {expected_unique} unique generations, got {len(existing_unique)}")

    # Join 684 condition rows with 612 unique generation outputs
    with open(COND_OUT_PATH, "w", encoding="utf-8") as fout:
        for crow in cond_rows:
            gen = existing_unique[crow["generation_cache_key"]]
            joined = {
                **crow,
                "model_id": gen["model_id"],
                "model_revision": gen["model_revision"],
                "n_chunks_included": gen["n_chunks_included"],
                "context_truncated": gen["context_truncated"],
                "included_chunk_ids": gen["included_chunk_ids"],
                "prompt_tokens": gen["prompt_tokens"],
                "completion_tokens": gen["completion_tokens"],
                "latency_ms": gen["latency_ms"],
                "abstained": gen["abstained"],
                "cited_refs": gen["cited_refs"],
                "answer": gen["answer"],
                "status": gen["status"],
            }
            fout.write(json.dumps(joined, ensure_ascii=False) + "\n")

    n_failures = sum(1 for r in existing_unique.values() if r.get("status") != "ok")
    manifest = {
        "completed_utc": datetime.now(timezone.utc).isoformat(),
        "snapshot_version": "stage4-v3.1-20261211",
        "generator": matrix_manifest["generator"],
        "counts": {
            "unique_generation_calls": len(existing_unique),
            "condition_rows": len(cond_rows),
            "deduplicated_cache_hits": sum(1 for c in cond_rows if c["deduplicated_cache_hit"]),
            "failures": n_failures,
        },
        "environment": {
            "python": platform.python_version(),
            "torch": torch.__version__,
            "transformers": transformers.__version__,
            "bitsandbytes": importlib.metadata.version("bitsandbytes"),
            "accelerate": importlib.metadata.version("accelerate"),
            "gpu_name": gpu_name,
            "peak_vram_gb": max(r["peak_vram_gb"] for r in existing_unique.values()),
        },
        "checksums_sha256": {
            **matrix_manifest["checksums_sha256"],
            "stage6_unique_generations.jsonl": sha256_file(UNIQUE_OUT_PATH),
            "stage6_condition_generations.jsonl": sha256_file(COND_OUT_PATH),
        },
    }
    FINAL_MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Milestone C complete: 612 unique / 684 condition rows written to {GEN_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
