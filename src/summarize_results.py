"""Summarize and compare Monte Carlo result CSV files for the case study."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


CORE_METRICS = ["auc", "recall", "precision", "f1", "accuracy"]
CONFUSION_COLUMNS = ["tn", "fp", "fn", "tp"]


def load_run_rows(path: str | Path) -> pd.DataFrame:
    """Load a result CSV and keep only genuine per-run rows."""

    df = pd.read_csv(path)

    # Historical files may contain aggregate MEAN/SD rows with missing seeds.
    if "seed" in df.columns:
        df = df[pd.to_numeric(df["seed"], errors="coerce").notna()].copy()
        df["seed"] = pd.to_numeric(df["seed"]).astype(int)

    return df.reset_index(drop=True)


def summarize(df: pd.DataFrame, label: str) -> None:
    """Print mean and sample standard deviation for available metrics."""

    print(f"\n{label}")
    print("-" * len(label))
    print(f"Runs: {len(df)}")

    for metric in CORE_METRICS:
        if metric in df.columns:
            print(
                f"{metric.upper():<10} "
                f"{df[metric].mean():.6f} ± {df[metric].std(ddof=1):.6f}"
            )

    if all(column in df.columns for column in CONFUSION_COLUMNS):
        print("\nConfusion-matrix counts (mean ± sample SD):")
        for column in CONFUSION_COLUMNS:
            print(
                f"{column.upper():<3} "
                f"{df[column].mean():.3f} ± {df[column].std(ddof=1):.3f}"
            )


def paired_f1_difference(
    baseline: pd.DataFrame,
    validity: pd.DataFrame,
) -> None:
    """Print the seed-matched baseline-minus-validity F1 difference."""

    required = {"seed", "f1"}
    if not required.issubset(baseline.columns) or not required.issubset(validity.columns):
        return

    paired = baseline[["seed", "f1"]].merge(
        validity[["seed", "f1"]],
        on="seed",
        suffixes=("_baseline", "_validity"),
    )

    if paired.empty:
        return

    difference = paired["f1_baseline"] - paired["f1_validity"]
    print("\nMatched-seed F1 difference (baseline - validity-oriented)")
    print("-----------------------------------------------------------")
    print(f"Matched seeds: {len(paired)}")
    print(f"Mean ± sample SD: {difference.mean():.6f} ± {difference.std(ddof=1):.6f}")


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""

    parser = argparse.ArgumentParser(
        description="Summarize baseline and validity-oriented case-study results."
    )
    parser.add_argument("baseline", help="Baseline result CSV.")
    parser.add_argument("validity", help="Validity-oriented result CSV.")
    return parser.parse_args()


def main() -> None:
    """Command-line entry point."""

    args = parse_args()
    baseline = load_run_rows(args.baseline)
    validity = load_run_rows(args.validity)

    summarize(baseline, "Baseline protocol")
    summarize(validity, "Validity-oriented protocol")
    paired_f1_difference(baseline, validity)


if __name__ == "__main__":
    main()
