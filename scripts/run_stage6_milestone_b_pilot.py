"""Stage 6 Milestone B (Colab GPU): Resumable 4-bit open-weight generator pilot.

Evaluates Qwen/Qwen2.5-7B-Instruct and google/gemma-2-9b-it (4-bit NF4) on the frozen
16 pilot queries using identical prompts, decoding settings, and 2,800-token context
budget. Saves every output immediately for resumable execution.

Requires CUDA GPU with transformers, bitsandbytes, accelerate, and huggingface_hub.
"""

from __future__ import annotations

import argparse
import gc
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

from src.generation.stage6_pilot import (
    MAX_CONTEXT_TOKENS,
    MAX_NEW_TOKENS,
    STAGE6_SYSTEM_PROMPT,
    build_stage6_user_prompt,
    evaluate_pilot_go_nogo,
    format_context_with_budget,
    score_pilot_output_tier1,
)

PILOT_DIR = ROOT_DIR / "experiments" / "results_v5_stage6" / "pilot"
PILOT_INPUTS_PATH = PILOT_DIR / "pilot_16_inputs.jsonl"
PILOT_REF_PATH = PILOT_DIR / "pilot_16_reference.jsonl"

PILOT_MODELS: tuple[dict[str, str], ...] = (
    {
        "model_id": "Qwen/Qwen2.5-7B-Instruct",
        "slug": "qwen2_5_7b_instruct_4bit",
        "license": "apache-2.0",
    },
    {
        "model_id": "google/gemma-2-9b-it",
        "slug": "gemma_2_9b_it_4bit",
        "license": "gemma",
    },
)


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _format_chat_messages(tokenizer: Any, model_id: str, user_prompt: str) -> str:
    """Apply chat template; fold system prompt into user message for Gemma-2 compatibility."""
    if "gemma-2" in model_id.lower():
        messages = [
            {"role": "user", "content": f"{STAGE6_SYSTEM_PROMPT}\n\n{user_prompt}"},
        ]
    else:
        messages = [
            {"role": "system", "content": STAGE6_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ]
    return tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)


def run_single_model_pilot(
    model_cfg: dict[str, str],
    pilot_inputs: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    model_id = model_cfg["model_id"]
    out_path = PILOT_DIR / f"pilot_outputs_{model_cfg['slug']}.jsonl"
    existing_rows = _load_jsonl(out_path)
    done_qids = {r["query_id"] for r in existing_rows}

    if len(done_qids) == len(pilot_inputs):
        print(f"[{model_id}] All {len(pilot_inputs)} pilot outputs already cached at {out_path}.")
        meta_path = PILOT_DIR / f"pilot_meta_{model_cfg['slug']}.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
        return existing_rows, meta

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU is required for 4-bit bitsandbytes pilot inference.")

    torch.manual_seed(42)
    torch.cuda.manual_seed_all(42)
    torch.cuda.reset_peak_memory_stats()

    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True,
    )
    t_load0 = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        quantization_config=bnb_config,
        device_map="auto",
    )
    model.eval()
    load_time_s = round(time.perf_counter() - t_load0, 2)
    revision = getattr(model.config, "_commit_hash", None) or "unknown"

    def _count_tokens(txt: str) -> int:
        return len(tokenizer.encode(txt, add_special_tokens=False))

    with open(out_path, "a", encoding="utf-8") as fout:
        for item in pilot_inputs:
            qid = item["query_id"]
            if qid in done_qids:
                continue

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
            prompt_text = _format_chat_messages(tokenizer, model_id, user_prompt)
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

            record = {
                "model_id": model_id,
                "model_revision": revision,
                "license": model_cfg["license"],
                "quantization": "bnb_4bit_nf4_double_fp16",
                "query_id": qid,
                "base_id": item["base_id"],
                "lang": item["lang"],
                "question": item["question"],
                "n_chunks_included": n_chunks,
                "context_truncated": truncated,
                "included_chunks": included_chunks,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": int(len(new_tokens)),
                "latency_ms": latency_ms,
                "peak_vram_gb": peak_vram_gb,
                "answer": answer,
                "created_utc": datetime.now(timezone.utc).isoformat(),
            }
            fout.write(json.dumps(record, ensure_ascii=False) + "\n")
            fout.flush()
            os.fsync(fout.fileno())
            existing_rows.append(record)
            print(f"[{model_id}] {qid}: {latency_ms:.0f} ms | VRAM {peak_vram_gb:.2f} GB")

    meta = {
        "model_id": model_id,
        "model_revision": revision,
        "license": model_cfg["license"],
        "quantization": "bnb_4bit_nf4_double_fp16",
        "decoding": {
            "do_sample": False,
            "temperature": 0.0,
            "top_p": 1.0,
            "max_new_tokens": MAX_NEW_TOKENS,
            "seed": 42,
        },
        "max_context_tokens": MAX_CONTEXT_TOKENS,
        "load_time_s": load_time_s,
        "peak_vram_gb": round(torch.cuda.max_memory_allocated() / (1024**3), 3),
        "gpu_name": torch.cuda.get_device_name(0),
        "packages": {
            "python": platform.python_version(),
            "torch": torch.__version__,
            "transformers": transformers.__version__,
            "bitsandbytes": importlib.metadata.version("bitsandbytes"),
            "accelerate": importlib.metadata.version("accelerate"),
        },
    }
    (PILOT_DIR / f"pilot_meta_{model_cfg['slug']}.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    del model
    del tokenizer
    gc.collect()
    torch.cuda.empty_cache()
    return existing_rows, meta


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 6 Milestone B: 4-bit Open-Weight Pilot")
    parser.add_argument(
        "--rubric-ratings",
        type=Path,
        default=None,
        help="Optional JSONL with human rubric scores (model_id, query_id, correctness, faithfulness).",
    )
    args = parser.parse_args()

    pilot_inputs = _load_jsonl(PILOT_INPUTS_PATH)
    pilot_refs = {r["query_id"]: r for r in _load_jsonl(PILOT_REF_PATH)}
    if len(pilot_inputs) != 16 or len(pilot_refs) != 16:
        raise RuntimeError(
            "Run scripts/prepare_stage6_milestone_b_pilot.py first to freeze 16 pilot inputs."
        )

    all_outputs: list[dict[str, Any]] = []
    model_metas: dict[str, Any] = {}
    for mcfg in PILOT_MODELS:
        rows, meta = run_single_model_pilot(mcfg, pilot_inputs)
        all_outputs.extend(rows)
        model_metas[mcfg["model_id"]] = meta

    scored = [score_pilot_output_tier1(r, pilot_refs[r["query_id"]]) for r in all_outputs]
    rubric_rows = _load_jsonl(args.rubric_ratings) if args.rubric_ratings else None
    decision = evaluate_pilot_go_nogo(scored, rubric_ratings=rubric_rows)

    report = {
        "evaluated_utc": datetime.now(timezone.utc).isoformat(),
        "models": model_metas,
        "tier1_scores": scored,
        "go_nogo_decision": decision,
    }
    (PILOT_DIR / "pilot_evaluation_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(decision, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
