"""Stage 5.3A — Isolated IndicTrans2 9-query translation pilot.

Evaluates `ai4bharat/indictrans2-indic-en-dist-200M` on 3 representative base IDs
(IMM-001, DRTB-001, WHOA-001) across hi, te, and hinglish (9 queries total).
Does NOT modify frozen Stage 4 data, generate all 93 translations, or run retrieval.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.evaluation.snapshot import load_and_validate_snapshot

MODEL_ID = "ai4bharat/indictrans2-indic-en-dist-200M"
PILOT_BASE_IDS: tuple[str, ...] = ("IMM-001", "DRTB-001", "WHOA-001")
PILOT_LANGS: tuple[str, ...] = ("hi", "te", "hinglish")
INDICTRANS_LANG_TAGS: dict[str, str] = {
    "hi": "hin_Deva",
    "te": "tel_Telu",
    # Direct Roman-script Hinglish test without silent transliteration
    "hinglish": "hin_Deva",
}
TARGET_LANG_TAG = "eng_Latn"


def select_pilot_questions(
    snapshot_dir: Path,
    base_ids: tuple[str, ...] = PILOT_BASE_IDS,
    langs: tuple[str, ...] = PILOT_LANGS,
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    snap = load_and_validate_snapshot(snapshot_dir=snapshot_dir)
    en_ref_by_base: dict[str, str] = {}
    by_base_lang: dict[tuple[str, str], dict[str, Any]] = {}
    for q in snap.questions:
        if q["question_language"] == "en":
            en_ref_by_base[q["base_id"]] = q["question"]
        by_base_lang[(q["base_id"], q["question_language"])] = q

    pilot: list[dict[str, Any]] = []
    for bid in base_ids:
        for lang in langs:
            pilot.append(by_base_lang[(bid, lang)])
    return pilot, en_ref_by_base


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 5.3A IndicTrans2 9-query pilot")
    parser.add_argument(
        "--snapshot-dir",
        type=Path,
        default=ROOT_DIR / "data" / "eval" / "snapshots" / "stage4-v3.1-20261211",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT_DIR / "experiments" / "results_v4_stage5" / "pilot_indictrans2",
    )
    parser.add_argument("--revision", default=None, help="Optional HF model revision SHA")
    args = parser.parse_args()

    pilot_questions, en_ref_by_base = select_pilot_questions(args.snapshot_dir)
    assert len(pilot_questions) == 9, f"Expected 9 pilot questions, got {len(pilot_questions)}"

    try:
        import torch
        from IndicTransToolkit import IndicProcessor
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    except ImportError as exc:
        print(
            "Missing IndicTrans2 runtime dependencies (torch, transformers, IndicTransToolkit). "
            "Run notebooks/stage5_3a_indictrans2_pilot.ipynb on Google Colab GPU or install "
            f"the documented dependencies. ImportError: {exc}",
            file=sys.stderr,
        )
        return 2

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32
    torch.manual_seed(42)

    t_load0 = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(
        MODEL_ID, revision=args.revision, trust_remote_code=True
    )
    model = AutoModelForSeq2SeqLM.from_pretrained(
        MODEL_ID,
        revision=args.revision,
        trust_remote_code=True,
        torch_dtype=dtype,
    ).to(device)
    model.eval()
    ip = IndicProcessor(inference=True)
    load_ms = (time.perf_counter() - t_load0) * 1000.0
    resolved_revision = getattr(model.config, "_commit_hash", None) or args.revision or "main"

    print(
        f"Loaded {MODEL_ID} (revision={resolved_revision}) on {device} ({dtype}) "
        f"in {load_ms:.1f} ms"
    )

    records: list[dict[str, Any]] = []
    for q in pilot_questions:
        src_lang = q["question_language"]
        src_tag = INDICTRANS_LANG_TAGS[src_lang]
        src_text = q["question"]
        translated = ""
        err: str | None = None

        t0 = time.perf_counter()
        try:
            batch = ip.preprocess_batch([src_text], src_lang=src_tag, tgt_lang=TARGET_LANG_TAG)
            inputs = tokenizer(
                batch,
                truncation=True,
                padding="longest",
                return_tensors="pt",
                return_attention_mask=True,
            ).to(device)
            with torch.no_grad():
                generated_tokens = model.generate(
                    **inputs,
                    use_cache=True,
                    min_length=0,
                    max_length=256,
                    num_beams=5,
                    num_return_sequences=1,
                )
            decoded = tokenizer.batch_decode(
                generated_tokens,
                skip_special_tokens=True,
                clean_up_tokenization_spaces=True,
            )
            translations = ip.postprocess_batch(decoded, lang=TARGET_LANG_TAG)
            translated = translations[0].strip() if translations else ""
        except Exception as exc:  # noqa: BLE001
            err = f"{type(exc).__name__}: {exc}"
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        records.append(
            {
                "question_id": q["question_id"],
                "base_id": q["base_id"],
                "source_language": src_lang,
                "src_lang_tag": src_tag,
                "tgt_lang_tag": TARGET_LANG_TAG,
                "original_question": src_text,
                "english_reference": en_ref_by_base[q["base_id"]],
                "translated_english_question": translated,
                "model_id": MODEL_ID,
                "model_revision": resolved_revision,
                "device": device,
                "inference_latency_ms": dt_ms,
                "error": err,
            }
        )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = args.output_dir / "pilot_translations.jsonl"
    with open(jsonl_path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    md_lines = [
        "# Stage 5.3A — IndicTrans2 9-Query Pilot Comparison Table",
        "",
        f"- **Model:** `{MODEL_ID}` (revision: `{resolved_revision}`)",
        f"- **Device:** `{device}` (`{dtype}`)",
        "",
        "| `question_id` | Lang | Tag | Latency (ms) | Original Question | Translated English | Error |",
        "| :--- | :--- | :--- | ---: | :--- | :--- | :--- |",
    ]
    for r in records:
        orig = r["original_question"].replace("|", "\\|")
        trans = r["translated_english_question"].replace("|", "\\|")
        err_s = (r["error"] or "None").replace("|", "\\|")
        md_lines.append(
            f"| `{r['question_id']}` | `{r['source_language']}` | `{r['src_lang_tag']}` | "
            f"{r['inference_latency_ms']:.1f} | {orig} | {trans} | {err_s} |"
        )
    md_path = args.output_dir / "pilot_comparison_table.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(f"Wrote {len(records)} pilot records to {jsonl_path}")
    print(f"Wrote comparison table to {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
