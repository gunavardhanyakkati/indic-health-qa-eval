# Stage 5 Frozen Translation Methodology (`stage5-mt-v1.0`)

**Snapshot:** `stage4-v3.1-20261211` (`31` answerable `primary_eval` `base_id`s × `4` languages = `124` queries: `31` `en` identity + `93` non-English).  
**Primary Model:** `ai4bharat/indictrans2-indic-en-dist-200M`  
**Pinned Revision:** `d66a2122ad6d28184f3dc3797b652bd80ae3f65f`  
**Config Artifact:** [`configs/stage5_translation_methodology.json`](file:///c:/project/indic-health-qa-eval/configs/stage5_translation_methodology.json)

---

## 1. Verified Runtime Environment

- `torch==2.14.1`
- `transformers==4.51.3` *(required: `transformers 5.24.1` caused decoder collapse to repeated token ID `700` / `","`)*
- `IndicTransToolkit==1.1.1`
- `ai4bharat-transliteration==1.1.3`
- `sentencepiece==0.2.3`
- `sacremoses==0.2.0`

---

## 2. Language Routes

| Language | Route | Source Tag | Target Tag | Preprocessing |
| :--- | :--- | :--- | :--- | :--- |
| `en` | Identity pass-through | `eng_Latn` | `eng_Latn` | None (`translated_text == source_text`, `is_identity=True`) |
| `hi` | Direct IndicTrans2 | `hin_Deva` | `eng_Latn` | `IndicProcessor(inference=True).preprocess_batch` |
| `te` | Direct IndicTrans2 | `tel_Telu` | `eng_Latn` | `IndicProcessor(inference=True).preprocess_batch` |
| `hinglish` | Token-preserving IndicXlit -> IndicTrans2 | `hin_Deva` | `eng_Latn` | `transliterate_hinglish_with_preservation` -> `IndicProcessor(inference=True).preprocess_batch` |

### Hinglish Token-Level Preservation (`IndicXlit`)
- **Engine:** `XlitEngine("hi", beam_width=10, rescore=True)` (`ai4bharat-transliteration==1.1.3`).
- **Preserved verbatim:** Acronyms/clinical codes (`>=2` uppercase letters or `/` + uppercase, e.g., `UIP`, `WHO`, `BPaLM`, `MDR/RR-TB`), numbers/ranges/durations (`6-month`, `26-week`, `6-59`, `15-49`), units (`mg`, `mcg`, `ml`, `g/dl`, `months`, `weeks`), and established English medical/entity terms (`PRESERVED_MEDICAL_AND_ENTITY_TERMS` in [`src/translation/hinglish_xlit.py`](file:///c:/project/indic-health-qa-eval/src/translation/hinglish_xlit.py)).
- **Transliterated:** Remaining Romanized Hindi tokens (`ke`, `kaun-kaun`, `dawaiyan`, `saal`, `kitni`, `hain`, etc.).

---

## 3. Inference, Decoding & Postprocessing

1. Load tokenizer and model with `revision="d66a2122ad6d28184f3dc3797b652bd80ae3f65f"`, `trust_remote_code=True`, `model.eval()`, `torch.manual_seed(42)`.
2. Preprocess via `IndicProcessor(inference=True).preprocess_batch([text], src_lang=src_tag, tgt_lang="eng_Latn")`.
3. Tokenize with `truncation=True, padding="longest", return_tensors="pt", return_attention_mask=True`.
4. Generate with `use_cache=True, min_length=0, max_length=256, num_beams=5, num_return_sequences=1`.
5. Decode inside `with tokenizer.as_target_tokenizer():` with `skip_special_tokens=True, clean_up_tokenization_spaces=True`.
6. Postprocess via `ip.postprocess_batch(..., lang="eng_Latn")`.

---

## 4. Quality Assessment Criteria

Each of the `93` translated queries is classified against the paired English reference (used **only** for post-hoc assessment, never passed to the model):
- **PASS:** Meaning and essential clinical/numeric/population/negation details preserved.
- **MINOR:** Meaning preserved with minor grammatical or formatting issues.
- **FAIL:** Material semantic distortion, omission, or mistranslation.

Execution failures (`status="failed"`) are tracked separately from semantic quality failures.

---

## 5. Pilot Validation Findings (Preserved Without Manual Repair)

- **Hinglish (`10` assessed):** `8 PASS`, `1 MINOR`, `1 FAIL` — `DRTB-007-hinglish` failed to preserve the frequency aspect of CBC monitoring.
- **Hindi (`10` assessed):** `9 PASS`, `1 MINOR`, `0 FAIL` — `DRTB-007-hi` received `MINOR` due to loss of explicit frequency wording.
- **Telugu (`10` assessed):** `8 PASS`, `0 MINOR`, `2 FAIL` — `IMM-011-te` translated *serious* as *severe*; `WHOA-003-te` altered the meaning of *"vitamins other than iron"*.
