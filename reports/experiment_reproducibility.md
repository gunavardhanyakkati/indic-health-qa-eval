# Experiment Reproducibility Guide — `indic-health-qa-eval`

## 1. Environment
- **OS:** Windows (local CPU) / Linux (Colab GPU)
- **Python:** `.venv\Scripts\python.exe` (Python 3.11.0)
- **Seed:** `seed: 42` (`random`, `numpy`, and `torch` when installed)
- **Core Packages:** `numpy`, `pandas`, `pymupdf`, `pyyaml`, `python-dotenv`, `tqdm`, `pytest`, `rank-bm25`, `faiss-cpu`

## 2. Exact Reproduction Commands (Local CPU)

```powershell
# 1. Validate evaluation datasets & near-duplicate checks
.\.venv\Scripts\python.exe scripts/validate_dataset.py

# 2. Run all 23 unit & integration tests
.\.venv\Scripts\python.exe -m pytest tests/ -v

# 3. Run audited v2 CPU benchmark (writes experiments/results_v2/)
.\.venv\Scripts\python.exe experiments/run_benchmark.py --config configs/experiments.yaml

# 4. Regenerate markdown tables directly from raw CSV
.\.venv\Scripts\python.exe scripts/generate_reports.py --csv experiments/results_v2/benchmark_summary.csv

# 5. Export human review sheet
.\.venv\Scripts\python.exe scripts/review_dataset.py --mode export-markdown
```

## 3. Colab GPU Experiments (Pending GPU Execution)
Run on a GPU runtime with `sentence-transformers`, `torch`, and `wandb` installed:

```bash
pip install sentence-transformers torch wandb
python experiments/run_benchmark.py --config configs/experiments_colab.yaml --device cuda --wandb
python scripts/generate_reports.py --csv experiments/results_colab/benchmark_summary.csv
```

## 4. API-Backed Translation / Generation (Optional)
Set `TRANSLATION_API_KEY` and/or `LLM_API_KEY` in `.env` (never commit `.env`). Translation calls are cached to `data/processed/translation_cache.json` via `CachedTranslator` so repeated runs incur zero duplicate API cost.
