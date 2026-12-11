"""Generate reproducible markdown result tables directly from raw benchmark CSVs."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]


def format_retrieval_table(df: pd.DataFrame) -> str:
    headers = [
        "Experiment",
        "Oracle?",
        "Strategy",
        "Chunking",
        "R@1",
        "R@5",
        "R@10 (95% CI)",
        "MRR",
        "nDCG@10",
        "`en` R@10",
        "`hi` R@10",
        "`te` R@10",
        "`hinglish` R@10",
        "Ret. ms/q",
    ]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| :--- | :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for _, r in df.iterrows():
        oracle = "Yes (upper bound)" if r.get("is_oracle_upper_bound", False) else "No"
        chunking = f"{r['chunking_strategy']} {int(r['chunk_size'])}"
        r10_ci = f"{r['recall_at_10']:.4f} ({r['r10_ci_low']:.4f}–{r['r10_ci_high']:.4f})"
        lat = r.get("retrieval_latency_ms", r.get("mean_latency_ms", 0.0))
        row = [
            f"`{r['experiment']}`",
            oracle,
            str(r["strategy"]),
            chunking,
            f"{r['recall_at_1']:.4f}",
            f"{r['recall_at_5']:.4f}",
            r10_ci,
            f"{r['mrr']:.4f}",
            f"{r['ndcg_at_10']:.4f}",
            f"{r['en_r10']:.4f}",
            f"{r['hi_r10']:.4f}",
            f"{r['te_r10']:.4f}",
            f"{r['hinglish_r10']:.4f}",
            f"{lat:.3f}",
        ]
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def format_generation_table(df: pd.DataFrame) -> str:
    gen_df = df[df["generator"].notna() & (df["generator"] != "none")]
    if gen_df.empty:
        return "_No generation experiments in summary._"
    headers = [
        "Experiment",
        "Generator",
        "Oracle?",
        "Answer F1",
        "Faithfulness",
        "Citation Acc",
        "Abstention Acc",
        "False Abstention",
        "Unsafe Claim Rate",
    ]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for _, r in gen_df.iterrows():
        oracle = "Yes" if r.get("is_oracle_upper_bound", False) else "No"
        row = [
            f"`{r['experiment']}`",
            f"`{r['generator']}`",
            oracle,
            f"{r['gen_answer_f1']:.4f}",
            f"{r['gen_faithfulness']:.4f}",
            f"{r['gen_citation_acc']:.4f}",
            f"{r['gen_abstention_acc']:.4f}",
            f"{r['gen_false_abstention']:.4f}",
            f"{r['gen_unsafe_claim_rate']:.4f}",
        ]
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate markdown tables from benchmark_summary.csv.")
    parser.add_argument(
        "--csv",
        type=Path,
        default=ROOT_DIR / "experiments" / "results_v2" / "benchmark_summary.csv",
    )
    args = parser.parse_args()
    df = pd.read_csv(args.csv)
    print("### Retrieval Table\n")
    print(format_retrieval_table(df))
    print("\n### Generation & Safety Table\n")
    print(format_generation_table(df))


if __name__ == "__main__":
    main()
