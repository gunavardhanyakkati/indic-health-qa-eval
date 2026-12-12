"""Stage 5.3B.5 — IndicXlit + IndicTrans2 (Condition B) 10-question Hinglish validation."""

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

from src.translation.hinglish_xlit import transliterate_hinglish_with_preservation

INDICTRANS2_MODEL_ID = "ai4bharat/indictrans2-indic-en-dist-200M"
INDICTRANS2_REVISION = "d66a2122ad6d28184f3dc3797b652bd80ae3f65f"
FROZEN_10_PATH = (
    ROOT_DIR
    / "experiments"
    / "results_v4_stage5"
    / "hinglish_validation_10"
    / "frozen_10_hinglish_questions.jsonl"
)


def main() -> int:
    try:
        import torch
        import transformers
        from ai4bharat.transliteration import XlitEngine
        from IndicTransToolkit import IndicProcessor
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    except ImportError as exc:
        print(
            "Missing runtime dependencies. Run notebooks/stage5_3b_5_hinglish_validation.ipynb "
            f"in Google Colab GPU. ImportError: {exc}",
            file=sys.stderr,
        )
        return 2

    assert transformers.__version__ == "4.51.3", f"Expected 4.51.3, got {transformers.__version__}"
    assert importlib.metadata.version("IndicTransToolkit") == "1.1.1"
    assert importlib.metadata.version("ai4bharat-transliteration") == "1.1.3"
    assert importlib.metadata.version("sentencepiece") == "0.2.3"
    assert importlib.metadata.version("sacremoses") == "0.2.0"

    with open(FROZEN_10_PATH, encoding="utf-8") as f:
        questions = [json.loads(line) for line in f if line.strip()]
    assert len(questions) == 10

    xlit_engine = XlitEngine("hi", beam_width=10, rescore=True)
    xlit_fn = lambda tok: xlit_engine.translit_sentence(tok)["hi"]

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

    out_dir = FROZEN_10_PATH.parent
    records: list[dict[str, Any]] = []
    for q in questions:
        t0 = time.perf_counter()
        xlit_res = transliterate_hinglish_with_preservation(q["question"], xlit_fn)
        xlit_ms = (time.perf_counter() - t0) * 1000.0

        t1 = time.perf_counter()
        prep = ip.preprocess_batch([xlit_res.devanagari_text], src_lang="hin_Deva", tgt_lang="eng_Latn")
        inputs = tokenizer(prep, truncation=True, padding="longest", return_tensors="pt", return_attention_mask=True).to(device)
        with torch.no_grad():
            gen = model.generate(**inputs, use_cache=True, min_length=0, max_length=256, num_beams=5, num_return_sequences=1)
        with tokenizer.as_target_tokenizer():
            raw_dec = tokenizer.batch_decode(gen.detach().cpu().tolist(), skip_special_tokens=True, clean_up_tokenization_spaces=True)
        final_en = ip.postprocess_batch(raw_dec, lang="eng_Latn")[0].strip()
        trans_ms = (time.perf_counter() - t1) * 1000.0

        records.append(
            {
                "base_id": q["base_id"],
                "question_id": q["question_id"],
                "topic": q["topic"],
                "original_hinglish": q["question"],
                "indicxlit_output": xlit_res.devanagari_text,
                "final_english_translation": final_en,
                "english_reference": q["english_reference"],
                "xlit_latency_ms": round(xlit_ms, 2),
                "indictrans2_latency_ms": round(trans_ms, 2),
                "total_translation_latency_ms": round(xlit_ms + trans_ms, 2),
                "model_id": INDICTRANS2_MODEL_ID,
                "model_revision": INDICTRANS2_REVISION,
            }
        )

    out_jsonl = out_dir / "hinglish_10_translations.jsonl"
    out_jsonl.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n", encoding="utf-8")
    print(f"Wrote {len(records)} translations to {out_jsonl}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
