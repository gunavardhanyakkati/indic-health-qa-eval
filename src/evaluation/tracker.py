"""Experiment tracking with optional Weights & Biases (W&B) and local CSV/JSONL."""

from __future__ import annotations

import csv
import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class ExperimentTracker:
    """Logs experiment configs and metrics to W&B (if enabled) and local files."""

    def __init__(
        self,
        project: str = "indic-health-qa-eval",
        output_dir: Path = Path("experiments/results"),
        use_wandb: bool = False,
    ) -> None:
        self.project = project
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.use_wandb = use_wandb and self._wandb_available()
        self._summary_rows: list[dict[str, Any]] = []

    @staticmethod
    def _wandb_available() -> bool:
        try:
            import wandb  # noqa: F401
            return bool(os.getenv("WANDB_API_KEY")) or os.getenv("WANDB_MODE") == "offline"
        except ImportError:
            return False

    def log_experiment(
        self,
        exp_name: str,
        config: dict[str, Any],
        summary_metrics: dict[str, Any],
        per_query_rows: list[dict[str, Any]],
    ) -> None:
        row = {"experiment": exp_name, **config, **summary_metrics}
        self._summary_rows.append(row)

        per_q_path = self.output_dir / f"{exp_name}_per_query.jsonl"
        with open(per_q_path, "w", encoding="utf-8") as f:
            for r in per_query_rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

        if self.use_wandb:
            import wandb

            run = wandb.init(
                project=self.project,
                name=exp_name,
                config=config,
                reinit=True,
            )
            wandb.log(summary_metrics)
            run.finish()

    def save_summary(self, filename: str = "benchmark_summary.csv") -> Path:
        out_path = self.output_dir / filename
        if not self._summary_rows:
            return out_path
        fieldnames = list(self._summary_rows[0].keys())
        for r in self._summary_rows[1:]:
            for k in r.keys():
                if k not in fieldnames:
                    fieldnames.append(k)
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(self._summary_rows)
        logger.info("Saved benchmark summary (%d runs) to %s", len(self._summary_rows), out_path)
        return out_path
