"""Stage 5.3B.2 — IndicTrans2 Model Loading and Decoder Diagnosis.

Inspects model.config, model.generation_config, tokenizer special tokens & language
mappings, first-step decoder logits (top 10), and official generation output on
one known valid Hindi Devanagari question (IMM-001-hi).
"""

from __future__ import annotations

import importlib.metadata
import json
import sys
from pathlib import Path
from typing import Any

MODEL_ID = "ai4bharat/indictrans2-indic-en-dist-200M"
MODEL_REVISION = "d66a2122ad6d28184f3dc3797b652bd80ae3f65f"
SRC_LANG = "hin_Deva"
TGT_LANG = "eng_Latn"
HINDI_TEST_SENTENCE = (
    "भारत के सार्वभौमिक टीकाकरण कार्यक्रम (UIP) के तहत जन्म के समय कौन-कौन से टीके लगाए जाते हैं?"
)


def main() -> int:
    try:
        import torch
        from IndicTransToolkit import IndicProcessor
        import transformers
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    except ImportError as exc:
        print(
            "Missing IndicTrans2 runtime dependencies (torch, transformers, IndicTransToolkit). "
            "Run notebooks/stage5_3b_2_model_diagnosis.ipynb on Google Colab GPU. "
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

    # 1. Inspect config, generation_config, and special tokens
    cfg = model.config
    gen_cfg = getattr(model, "generation_config", None)
    lang_map = getattr(tokenizer, "lang_code_to_id", None)

    def _safe_tok_id(tok: str) -> Any:
        try:
            return tokenizer.convert_tokens_to_ids(tok)
        except Exception as e:  # noqa: BLE001
            return f"error: {e}"

    config_report = {
        "versions": {
            "torch": torch.__version__,
            "transformers": transformers.__version__,
            "IndicTransToolkit": importlib.metadata.version("IndicTransToolkit"),
            "device": device,
            "dtype": str(dtype),
        },
        "model_config_tokens": {
            "decoder_start_token_id": getattr(cfg, "decoder_start_token_id", None),
            "bos_token_id": getattr(cfg, "bos_token_id", None),
            "eos_token_id": getattr(cfg, "eos_token_id", None),
            "pad_token_id": getattr(cfg, "pad_token_id", None),
            "forced_bos_token_id": getattr(cfg, "forced_bos_token_id", None),
            "forced_eos_token_id": getattr(cfg, "forced_eos_token_id", None),
        },
        "generation_config": gen_cfg.to_dict() if gen_cfg is not None else None,
        "tokenizer_special_tokens": {
            "special_tokens_map": tokenizer.special_tokens_map,
            "all_special_tokens": tokenizer.all_special_tokens,
            "all_special_ids": tokenizer.all_special_ids,
            "has_lang_code_to_id": lang_map is not None,
            "hin_Deva_id": lang_map.get("hin_Deva") if isinstance(lang_map, dict) else _safe_tok_id("hin_Deva"),
            "eng_Latn_id": lang_map.get("eng_Latn") if isinstance(lang_map, dict) else _safe_tok_id("eng_Latn"),
        },
    }

    # 2. Forward pass & first-step decoder logits on valid Hindi Devanagari sentence
    batch = ip.preprocess_batch([HINDI_TEST_SENTENCE], src_lang=SRC_LANG, tgt_lang=TGT_LANG)
    inputs = tokenizer(
        batch,
        truncation=True,
        padding="longest",
        return_tensors="pt",
        return_attention_mask=True,
    ).to(device)

    start_id = getattr(cfg, "decoder_start_token_id", None)
    if start_id is None:
        start_id = getattr(cfg, "eos_token_id", 2)
    decoder_input_ids = torch.tensor([[start_id]], device=device, dtype=torch.long)

    with torch.no_grad():
        fwd = model(**inputs, decoder_input_ids=decoder_input_ids)
        logits = fwd.logits[0, -1, :]
        has_nan = bool(torch.isnan(logits).any().item())
        has_inf = bool(torch.isinf(logits).any().item())
        top10 = torch.topk(logits.float(), k=10)

    top10_tokens = []
    for tid, score in zip(top10.indices.tolist(), top10.values.tolist()):
        with tokenizer.as_target_tokenizer():
            tgt_tok = tokenizer.decode([tid], skip_special_tokens=False)
        src_tok = tokenizer.decode([tid], skip_special_tokens=False)
        top10_tokens.append(
            {
                "token_id": tid,
                "logit": round(score, 4),
                "target_decoded": tgt_tok,
                "default_decoded": src_tok,
            }
        )

    # 3. Official documented generation
    with torch.no_grad():
        gen_tokens = model.generate(
            **inputs,
            use_cache=True,
            min_length=0,
            max_length=256,
            num_beams=5,
            num_return_sequences=1,
        )

    raw_ids = gen_tokens[0].tolist()
    dec_default_skip = tokenizer.batch_decode(gen_tokens, skip_special_tokens=True, clean_up_tokenization_spaces=True)
    dec_default_noskip = tokenizer.batch_decode(gen_tokens, skip_special_tokens=False, clean_up_tokenization_spaces=True)
    with tokenizer.as_target_tokenizer():
        dec_tgt_skip = tokenizer.batch_decode(gen_tokens, skip_special_tokens=True, clean_up_tokenization_spaces=True)
        dec_tgt_noskip = tokenizer.batch_decode(gen_tokens, skip_special_tokens=False, clean_up_tokenization_spaces=True)

    post_default = ip.postprocess_batch(dec_default_skip, lang=TGT_LANG)
    post_tgt = ip.postprocess_batch(dec_tgt_skip, lang=TGT_LANG)

    report = {
        "config_report": config_report,
        "hindi_input": HINDI_TEST_SENTENCE,
        "preprocessed_batch": batch[0],
        "first_step_logits": {
            "decoder_start_token_id_used": start_id,
            "has_nan": has_nan,
            "has_inf": has_inf,
            "top10": top10_tokens,
        },
        "generation_output": {
            "raw_token_ids": raw_ids,
            "decoded_default_skip_true": dec_default_skip[0],
            "decoded_default_skip_false": dec_default_noskip[0],
            "decoded_as_target_skip_true": dec_tgt_skip[0],
            "decoded_as_target_skip_false": dec_tgt_noskip[0],
            "postprocessed_default": post_default[0],
            "postprocessed_as_target": post_tgt[0],
        },
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
