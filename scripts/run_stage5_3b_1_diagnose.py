"""Stage 5.3B.1 — Diagnose IndicTrans2 Hinglish translation failure (DRTB-001-hinglish).

Runs 3 isolated conditions on DRTB-001-hinglish using pinned IndicTrans2 revision
`d66a2122ad6d28184f3dc3797b652bd80ae3f65f` with full 9-field instrumentation:
  A. Original Roman Hinglish
  B. IndicXlit mixed-script output
  C. IndicXlit output with English technical terms protected via placeholders
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import warnings
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

MODEL_ID = "ai4bharat/indictrans2-indic-en-dist-200M"
MODEL_REVISION = "d66a2122ad6d28184f3dc3797b652bd80ae3f65f"
SRC_LANG = "hin_Deva"
TGT_LANG = "eng_Latn"

ORIGINAL_ROMAN = (
    "MDR/RR-TB ke 6-month (26-week) BPaLM regimen mein kaun si char dawaiyan hoti hain?"
)
INDICXLIT_MIXED = (
    "MDR/RR-TB के 6-month (26-week) BPaLM regimen में कौन सी चार दवाइयां होती हैं?"
)
TECHNICAL_PHRASES: tuple[str, ...] = (
    "MDR/RR-TB",
    "6-month",
    "26-week",
    "BPaLM regimen",
)


def protect_with_placeholders(
    text: str,
    phrases: tuple[str, ...] = TECHNICAL_PHRASES,
) -> tuple[str, dict[str, str]]:
    """Replace English technical terms with opaque alphanumeric placeholders."""
    mapping: dict[str, str] = {}
    protected = text
    for idx, phrase in enumerate(phrases):
        token = f"XTERM{idx}X"
        if phrase in protected:
            protected = protected.replace(phrase, token, 1)
            mapping[token] = phrase
    return protected, mapping


def restore_placeholders(text: str, mapping: dict[str, str]) -> str:
    """Restore placeholders back to their original English technical phrases."""
    restored = text
    for token, phrase in mapping.items():
        restored = re.sub(re.escape(token), phrase, restored, flags=re.IGNORECASE)
    return restored


def run_instrumented_condition(
    name: str,
    input_text: str,
    ip: Any,
    tokenizer: Any,
    model: Any,
    device: str,
    gen_kwargs: dict[str, Any],
    placeholder_map: dict[str, str] | None = None,
) -> dict[str, Any]:
    import torch

    captured_warnings: list[str] = []
    exc_str: str | None = None
    preprocessed: list[str] = []
    input_ids_list: list[int] = []
    input_shape: list[int] = []
    attn_shape: list[int] = []
    attn_sum: int = 0
    decoded_tokens: list[str] = []
    gen_ids_list: list[int] = []
    gen_shape: list[int] = []
    raw_decoded: str = ""
    postprocessed: str = ""
    final_output: str = ""

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            preprocessed = ip.preprocess_batch([input_text], src_lang=SRC_LANG, tgt_lang=TGT_LANG)
            inputs = tokenizer(
                preprocessed,
                truncation=True,
                padding="longest",
                return_tensors="pt",
                return_attention_mask=True,
            ).to(device)
            input_shape = list(inputs["input_ids"].shape)
            attn_shape = list(inputs["attention_mask"].shape)
            attn_sum = int(inputs["attention_mask"].sum().item())
            input_ids_list = inputs["input_ids"][0].tolist()
            decoded_tokens = tokenizer.convert_ids_to_tokens(input_ids_list)

            with torch.no_grad():
                generated_tokens = model.generate(**inputs, **gen_kwargs)

            gen_shape = list(generated_tokens.shape)
            gen_ids_list = generated_tokens[0].tolist()
            raw_decoded_list = tokenizer.batch_decode(
                generated_tokens,
                skip_special_tokens=True,
                clean_up_tokenization_spaces=True,
            )
            raw_decoded = raw_decoded_list[0] if raw_decoded_list else ""
            post_list = ip.postprocess_batch(raw_decoded_list, lang=TGT_LANG)
            postprocessed = post_list[0].strip() if post_list else ""
            final_output = (
                restore_placeholders(postprocessed, placeholder_map)
                if placeholder_map
                else postprocessed
            )
        except Exception as exc:  # noqa: BLE001
            exc_str = f"{type(exc).__name__}: {exc}"

        captured_warnings = [f"{w.category.__name__}: {w.message}" for w in caught]

    return {
        "condition": name,
        "exact_input_string": input_text,
        "src_lang": SRC_LANG,
        "tgt_lang": TGT_LANG,
        "indicprocessor_preprocessed": preprocessed[0] if preprocessed else "",
        "tokenizer_input_ids": input_ids_list,
        "tokenizer_input_shape": input_shape,
        "attention_mask_shape": attn_shape,
        "attention_mask_active_tokens": attn_sum,
        "tokenizer_decoded_tokens": decoded_tokens,
        "raw_generated_token_ids": gen_ids_list,
        "raw_generated_shape": gen_shape,
        "raw_decoded_output": raw_decoded,
        "postprocessed_output": postprocessed,
        "final_output": final_output,
        "generation_config": gen_kwargs,
        "model_id": MODEL_ID,
        "model_revision": getattr(model.config, "_commit_hash", MODEL_REVISION),
        "exceptions": exc_str,
        "warnings": captured_warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 5.3B.1 IndicTrans2 failure diagnostic")
    parser.add_argument(
        "--output-path",
        type=Path,
        default=ROOT_DIR
        / "experiments"
        / "results_v4_stage5"
        / "pilot_indicxlit"
        / "diagnose_drtb001_hinglish.json",
    )
    args = parser.parse_args()

    try:
        import torch
        from IndicTransToolkit import IndicProcessor
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    except ImportError as exc:
        print(
            "Missing IndicTrans2 runtime dependencies (torch, transformers, IndicTransToolkit). "
            "Run notebooks/stage5_3b_1_diagnose.ipynb on Google Colab GPU. "
            f"ImportError: {exc}",
            file=sys.stderr,
        )
        return 2

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32
    torch.manual_seed(42)

    tokenizer = AutoTokenizer.from_pretrained(
        MODEL_ID, revision=MODEL_REVISION, trust_remote_code=True
    )
    model = AutoModelForSeq2SeqLM.from_pretrained(
        MODEL_ID,
        revision=MODEL_REVISION,
        trust_remote_code=True,
        torch_dtype=dtype,
    ).to(device)
    model.eval()
    ip = IndicProcessor(inference=True)

    base_gen_kwargs = {
        "use_cache": True,
        "min_length": 0,
        "max_length": 256,
        "num_beams": 5,
        "num_return_sequences": 1,
    }
    nocache_gen_kwargs = {
        "use_cache": False,
        "min_length": 0,
        "max_length": 256,
        "num_beams": 5,
        "num_return_sequences": 1,
    }

    cond_c_input, cond_c_map = protect_with_placeholders(INDICXLIT_MIXED)

    results = [
        run_instrumented_condition("A_original_roman", ORIGINAL_ROMAN, ip, tokenizer, model, device, base_gen_kwargs),
        run_instrumented_condition("B_indicxlit_mixed", INDICXLIT_MIXED, ip, tokenizer, model, device, base_gen_kwargs),
        run_instrumented_condition("B2_indicxlit_mixed_use_cache_false", INDICXLIT_MIXED, ip, tokenizer, model, device, nocache_gen_kwargs),
        run_instrumented_condition("C_indicxlit_placeholders", cond_c_input, ip, tokenizer, model, device, base_gen_kwargs, cond_c_map),
        run_instrumented_condition("C2_indicxlit_placeholders_use_cache_false", cond_c_input, ip, tokenizer, model, device, nocache_gen_kwargs, cond_c_map),
    ]

    args.output_path.parent.mkdir(parents=True, exist_ok=True)
    args.output_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote diagnostic report to {args.output_path}")
    for r in results:
        print(
            f"[{r['condition']}] raw={r['raw_decoded_output']!r} | "
            f"post={r['postprocessed_output']!r} | final={r['final_output']!r} | err={r['exceptions']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
