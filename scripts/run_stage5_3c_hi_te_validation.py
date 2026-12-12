"""Stage 5.3C — Direct IndicTrans2 Validation for Hindi and Telugu (10 base_ids = 20 rows)."""

from __future__ import annotations

import importlib.metadata
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

INDICTRANS2_MODEL_ID = "ai4bharat/indictrans2-indic-en-dist-200M"
INDICTRANS2_REVISION = "d66a2122ad6d28184f3dc3797b652bd80ae3f65f"
FROZEN_20_PATH = (
    ROOT_DIR
    / "experiments"
    / "results_v4_stage5"
    / "hi_te_validation_20"
    / "frozen_10_base_ids_hi_te.jsonl"
)
LANG_TAGS: dict[str, str] = {"hi": "hin_Deva", "te": "tel_Telu"}


def main() -> int:
    try:
        import torch
        import transformers
        from IndicTransToolkit import IndicProcessor
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    except ImportError as exc:
        print(
            "Missing runtime dependencies. Run notebooks/stage5_3c_hi_te_validation.ipynb "
            f"in Google Colab GPU. ImportError: {exc}",
            file=sys.stderr,
        )
        return 2

    assert transformers.__version__ == "4.51.3", f"Expected 4.51.3, got {transformers.__version__}"
    assert importlib.metadata.version("IndicTransToolkit") == "1.1.1"
    assert importlib.metadata.version("sentencepiece") == "0.2.3"
    assert importlib.metadata.version("sacremoses") == "0.2.0"

    with open(FROZEN_20_PATH, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    assert len(rows) == 20

    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(42)
    tokenizer = AutoTokenizer.from_pretrained(
        INDICTRANS2_MODEL_ID, revision=INDICTRANS2_REVISION, trust_remote_code=True
    )
    model = AutoModelForSeq2SeqLM.from_pretrained(
        INDICTRANS2_MODEL_ID, revision=INDICTRANS2_REVISION, trust_remote_code=True
    ).to(device)
    model.eval()
    ip = IndicProcessor(inference=True)

    records: list[dict[str, Any]] = []
    for q in rows:
        src_lang = q["question_language"]
        src_tag = LANG_TAGS[src_lang]
        t0 = time.perf_counter()
        prep = ip.preprocess_batch([q["question"]], src_lang=src_tag, tgt_lang="eng_Latn")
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

        records.append(
            {
                "base_id": q["base_id"],
                "question_id": q["question_id"],
                "source_language": src_lang,
                "src_lang_tag": src_tag,
                "original_question": q["question"],
                "translated_english_question": final_en,
                "generated_token_ids": gen[0].detach().cpu().tolist(),
                "translation_latency_ms": dt_ms,
                "english_reference": q["english_reference"],
                "model_id": INDICTRANS2_MODEL_ID,
                "model_revision": INDICTRANS2_REVISION,
            }
        )

    out_jsonl = FROZEN_20_PATH.parent / "hi_te_20_translations.jsonl"
    out_jsonl.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n", encoding="utf-8")
    print(f"Wrote {len(records)} translations to {out_jsonl}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
