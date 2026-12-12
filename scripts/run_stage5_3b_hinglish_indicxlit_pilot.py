"""Stage 5.3B — Hinglish Transliteration Pilot (IndicXlit -> IndicTrans2).

Evaluates: Original Roman Hinglish -> IndicXlit -> Devanagari -> IndicTrans2 -> English
on the exact 3 Hinglish pilot questions (IMM-001-hinglish, DRTB-001-hinglish, WHOA-001-hinglish).
Treats this pipeline (Condition B) strictly separately from Direct IndicTrans2 (Condition A).
"""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.evaluation.snapshot import load_and_validate_snapshot
from src.translation.hinglish_xlit import transliterate_hinglish_with_preservation

INDICTRANS2_MODEL_ID = "ai4bharat/indictrans2-indic-en-dist-200M"
INDICTRANS2_REVISION = "d66a2122ad6d28184f3dc3797b652bd80ae3f65f"
PILOT_BASE_IDS: tuple[str, ...] = ("IMM-001", "DRTB-001", "WHOA-001")


def select_hinglish_pilot(snapshot_dir: Path) -> tuple[list[dict[str, Any]], dict[str, str]]:
    snap = load_and_validate_snapshot(snapshot_dir=snapshot_dir)
    en_refs: dict[str, str] = {}
    hinglish_by_base: dict[str, dict[str, Any]] = {}
    for q in snap.questions:
        if q["question_language"] == "en":
            en_refs[q["base_id"]] = q["question"]
        elif q["question_language"] == "hinglish":
            hinglish_by_base[q["base_id"]] = q
    return [hinglish_by_base[bid] for bid in PILOT_BASE_IDS], en_refs


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 5.3B Hinglish IndicXlit -> IndicTrans2 pilot")
    parser.add_argument(
        "--snapshot-dir",
        type=Path,
        default=ROOT_DIR / "data" / "eval" / "snapshots" / "stage4-v3.1-20261211",
    )
    parser.add_argument(
        "--direct-pilot-jsonl",
        type=Path,
        default=ROOT_DIR / "experiments" / "results_v4_stage5" / "pilot_indictrans2" / "pilot_translations.jsonl",
        help="Optional read-only Stage 5.3A direct pilot JSONL for side-by-side comparison.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT_DIR / "experiments" / "results_v4_stage5" / "pilot_indicxlit",
    )
    args = parser.parse_args()

    pilot_questions, en_refs = select_hinglish_pilot(args.snapshot_dir)
    assert len(pilot_questions) == 3

    direct_by_qid: dict[str, str] = {}
    if args.direct_pilot_jsonl.exists():
        with open(args.direct_pilot_jsonl, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    row = json.loads(line)
                    direct_by_qid[row["question_id"]] = row.get("translated_english_question", "")

    try:
        import torch
        from ai4bharat.transliteration import XlitEngine
        from IndicTransToolkit import IndicProcessor
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    except ImportError as exc:
        print(
            "Missing IndicXlit/IndicTrans2 dependencies (torch, transformers, IndicTransToolkit, "
            "ai4bharat-transliteration). Run notebooks/stage5_3b_hinglish_indicxlit_pilot.ipynb "
            f"on Google Colab GPU. ImportError: {exc}",
            file=sys.stderr,
        )
        return 2

    xlit_version = importlib.metadata.version("ai4bharat-transliteration")
    xlit_engine = XlitEngine("hi", beam_width=10, rescore=True)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32
    torch.manual_seed(42)

    tokenizer = AutoTokenizer.from_pretrained(
        INDICTRANS2_MODEL_ID, revision=INDICTRANS2_REVISION, trust_remote_code=True
    )
    model = AutoModelForSeq2SeqLM.from_pretrained(
        INDICTRANS2_MODEL_ID,
        revision=INDICTRANS2_REVISION,
        trust_remote_code=True,
        torch_dtype=dtype,
    ).to(device)
    model.eval()
    ip = IndicProcessor(inference=True)
    resolved_it2_rev = getattr(model.config, "_commit_hash", None) or INDICTRANS2_REVISION

    def _xlit_token(tok: str) -> str:
        res = xlit_engine.translit_sentence(tok)
        return res["hi"] if isinstance(res, dict) else str(res)

    records: list[dict[str, Any]] = []
    for q in pilot_questions:
        qid = q["question_id"]
        bid = q["base_id"]
        orig = q["question"]

        t_x0 = time.perf_counter()
        xlit_res = transliterate_hinglish_with_preservation(orig, _xlit_token)
        xlit_ms = round((time.perf_counter() - t_x0) * 1000.0, 2)

        translated = ""
        err: str | None = None
        t_t0 = time.perf_counter()
        try:
            batch = ip.preprocess_batch(
                [xlit_res.devanagari_text], src_lang="hin_Deva", tgt_lang="eng_Latn"
            )
            inputs = tokenizer(
                batch,
                truncation=True,
                padding="longest",
                return_tensors="pt",
                return_attention_mask=True,
            ).to(device)
            with torch.no_grad():
                gen_tokens = model.generate(
                    **inputs,
                    use_cache=True,
                    min_length=0,
                    max_length=256,
                    num_beams=5,
                    num_return_sequences=1,
                )
            decoded = tokenizer.batch_decode(
                gen_tokens, skip_special_tokens=True, clean_up_tokenization_spaces=True
            )
            out = ip.postprocess_batch(decoded, lang="eng_Latn")
            translated = out[0].strip() if out else ""
        except Exception as exc:  # noqa: BLE001
            err = f"{type(exc).__name__}: {exc}"
        trans_ms = round((time.perf_counter() - t_t0) * 1000.0, 2)

        records.append(
            {
                "question_id": qid,
                "base_id": bid,
                "condition": "B_indicxlit_then_indictrans2",
                "original_hinglish": orig,
                "direct_indictrans2_translation": direct_by_qid.get(qid, "[from Stage 5.3A Colab run]"),
                "indicxlit_devanagari": xlit_res.devanagari_text,
                "preserved_tokens": list(xlit_res.preserved_tokens),
                "indictrans2_after_translit": translated,
                "reference_english": en_refs[bid],
                "transliteration_latency_ms": xlit_ms,
                "translation_latency_ms": trans_ms,
                "indicxlit_version": xlit_version,
                "indicxlit_settings": {"lang": "hi", "beam_width": 10, "rescore": True},
                "indictrans2_model_id": INDICTRANS2_MODEL_ID,
                "indictrans2_revision": resolved_it2_rev,
                "decoding_params": {"num_beams": 5, "max_length": 256, "do_sample": False},
                "device": device,
                "error": err,
            }
        )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    out_jsonl = args.output_dir / "pilot_indicxlit_translations.jsonl"
    with open(out_jsonl, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    md_lines = [
        "# Stage 5.3B — Hinglish Transliteration Pilot Comparison Table",
        "",
        f"- **Condition B:** `IndicXlit (v{xlit_version}, beam_width=10, rescore=True)` -> `{INDICTRANS2_MODEL_ID}@{resolved_it2_rev}` (`{device}`)",
        "",
        "| `question_id` | Original Hinglish | Direct IndicTrans2 (Cond A) | IndicXlit Devanagari | IndicTrans2 After Xlit (Cond B) | Reference English | Xlit ms | Trans ms | Error |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | ---: | ---: | :--- |",
    ]
    for r in records:
        md_lines.append(
            f"| `{r['question_id']}` | {r['original_hinglish']} | {r['direct_indictrans2_translation']} | "
            f"{r['indicxlit_devanagari']} | {r['indictrans2_after_translit']} | {r['reference_english']} | "
            f"{r['transliteration_latency_ms']:.1f} | {r['translation_latency_ms']:.1f} | {r['error'] or 'None'} |"
        )
    out_md = args.output_dir / "pilot_indicxlit_comparison.md"
    out_md.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(f"Wrote {out_jsonl} and {out_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
