"""Unit tests for Stage 5.4 artifact integrity and review table generation."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from scripts.validate_stage5_4_translations import validate_and_generate_reports
from src.evaluation.snapshot import load_and_validate_snapshot
from src.translation.artifacts import generate_translation_artifact
from src.translation.translator import OpenAICompatibleTranslator

ROOT_DIR = Path(__file__).resolve().parents[1]
FROZEN_SNAPSHOT_DIR = ROOT_DIR / "data" / "eval" / "snapshots" / "stage4-v3.1-20261211"
CORPUS_PAGES_PATH = ROOT_DIR / "data" / "processed" / "quality_checked_pages.jsonl"
CORPUS_SHA256 = "067a0813cbdc5195b869fac555a184238b7cee82c137f144ea94625b90517036"


def test_validate_stage5_4_generates_integrity_and_93_review_table(tmp_path: Path) -> None:
    snap = load_and_validate_snapshot(FROZEN_SNAPSHOT_DIR)
    art_path = tmp_path / "translations_indictrans2_v1.jsonl"

    from io import BytesIO

    class _Resp:
        def read(self):
            return json.dumps(
                {
                    "choices": [{"message": {"content": "Translated question"}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 5},
                }
            ).encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    inner = OpenAICompatibleTranslator(api_key="k", model="gpt-4o-mini")
    with patch("urllib.request.urlopen", return_value=_Resp()):
        generate_translation_artifact(snap.questions, inner, art_path, snap.version_id)

    report = validate_and_generate_reports(
        artifact_path=art_path,
        snapshot_dir=FROZEN_SNAPSHOT_DIR,
        output_dir=tmp_path / "out",
        pages_path=CORPUS_PAGES_PATH,
        expected_corpus_sha256=CORPUS_SHA256,
    )
    assert report["total_rows"] == 124
    assert report["rows_per_language"] == {"en": 31, "hi": 31, "te": 31, "hinglish": 31}
    assert report["unique_base_ids"] == 31
    assert report["execution_failures_count"] == 0
    assert report["complete_for_primary_eval"] is True
    assert report["corpus_checksum_verified"] is True
    assert Path(report["review_table_path"]).exists()
    assert Path(report["execution_failures_report"]).exists()
