"""Aggregate the instrumented re-runs into the tables and figure requested by the reviewers.

Inputs (produced by ``run_protocol_instrumented.py``)::

    <root>/baseline/runs.csv   <root>/baseline/epochs.csv
    <root>/validity/runs.csv   <root>/validity/epochs.csv

Outputs (written to ``<root>/summary/``):

* ``summary_table.csv`` / ``summary_table.tex`` — mean ± sample SD per protocol of
  AUC, precision, recall, F1, accuracy, confusion counts and selected epoch, plus
  the trivial reference classifiers (replacement for Tables 15–16 of the paper);
* ``per_run_<protocol>.tex`` — one row per seed with TN/FP/FN/TP, precision,
  recall, F1, AUC and selected epoch (the per-run report requested by Reviewer 2);
* ``per_run_paired.tex`` — the two protocols side by side, matched by seed;
* ``paired_comparison.csv`` — paired difference baseline − validity per seed with
  mean, SD, 95 % t-interval and Wilcoxon signed-rank p-value;
* ``epoch_curves.pdf`` / ``.png`` — training loss and selection-set F1 per epoch
  (mean ± SD across runs) for both protocols;
* ``consistency_report.txt`` — self-consistency checks of every run (argmax vs
  threshold rule; AUC inside the bounds implied by the operating point) and the
  comparison against the trivial classifiers;
* ``numbers_for_letter.md`` — the key figures, formatted for the response letter.

Usage::

    python src/aggregate_results.py --root results/instrumented
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless rendering (Colab / servers)
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

PROTOCOLS = ("baseline", "validity")
LABELS = {"baseline": "Baseline protocol", "validity": "Validity-oriented protocol"}
# Colourblind-safe pair (Okabe–Ito blue / vermillion); line style doubles as a
# second encoding so the figure also survives greyscale printing.
COLORS = {"baseline": "#0072B2", "validity": "#D55E00"}
STYLES = {"baseline": "-", "validity": "--"}

METRICS = ["auc", "precision", "recall", "f1", "accuracy", "tn", "fp", "fn", "tp", "selected_epoch"]


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
def load_protocol(root: Path, protocol: str) -> tuple[pd.DataFrame | None, pd.DataFrame | None]:
    """Return (runs, epochs) data frames for one protocol, or (None, None) if absent.

    Seeds may have been run in parallel shards written to sibling folders such as
    ``validity``, ``validity_s2``, ``validity_s3``; every folder whose name starts
    with the protocol name is read and concatenated (duplicated seeds keep the
    last row).
    """

    folders = sorted(p for p in root.glob(f"{protocol}*") if p.is_dir())
    runs_parts = [pd.read_csv(p / "runs.csv") for p in folders if (p / "runs.csv").exists()]
    epochs_parts = [pd.read_csv(p / "epochs.csv") for p in folders if (p / "epochs.csv").exists()]
    runs = pd.concat(runs_parts, ignore_index=True) if runs_parts else None
    epochs = pd.concat(epochs_parts, ignore_index=True) if epochs_parts else None
    if runs is not None:
        runs = runs.drop_duplicates("seed", keep="last").sort_values("seed").reset_index(drop=True)
    if epochs is not None:
        epochs = epochs.drop_duplicates(["seed", "epoch"], keep="last").sort_values(["seed", "epoch"])
    return runs, epochs


def mean_sd(series: pd.Series) -> tuple[float, float]:
    """Mean and *sample* standard deviation (ddof=1), as reported in the paper."""

    return float(series.mean()), float(series.std(ddof=1)) if len(series) > 1 else float("nan")


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------
def summary_table(runs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Mean ± SD of every metric per protocol, in a tidy long format."""

    rows = []
    for protocol, df in runs.items():
        for metric in METRICS:
            mean, sd = mean_sd(df[metric])
            rows.append({"protocol": protocol, "metric": metric, "n_runs": len(df), "mean": mean, "sd": sd,
                         "min": float(df[metric].min()), "max": float(df[metric].max())})
        # Trivial references are identical across runs of a protocol (fixed partition sizes).
        for ref in ("f1_all_malicious", "f1_random_half", "accuracy_majority"):
            if ref in df:
                rows.append({"protocol": protocol, "metric": ref, "n_runs": len(df),
                             "mean": float(df[ref].mean()), "sd": 0.0,
                             "min": float(df[ref].min()), "max": float(df[ref].max())})
    return pd.DataFrame(rows)


def summary_to_latex(summary: pd.DataFrame) -> str:
    """Compact LaTeX table: one column per protocol, mean ± SD per metric."""

    pretty = {
        "auc": "ROC AUC", "precision": "Precision", "recall": "Recall", "f1": "F1-score",
        "accuracy": "Accuracy", "tn": "TN", "fp": "FP", "fn": "FN", "tp": "TP",
        "selected_epoch": "Selected epoch", "f1_all_malicious": "F1, all-malicious reference",
        "f1_random_half": "F1, random-half reference", "accuracy_majority": "Accuracy, majority reference",
    }
    protocols = [p for p in PROTOCOLS if p in set(summary.protocol)]
    lines = [
        "\\begin{tabular}{l" + "c" * len(protocols) + "}",
        "\\toprule",
        "Metric & " + " & ".join(LABELS[p] for p in protocols) + " \\\\",
        "\\midrule",
    ]
    for metric in list(pretty):
        cells = []
        for p in protocols:
            row = summary[(summary.protocol == p) & (summary.metric == metric)]
            if row.empty:
                cells.append("--")
                continue
            mean, sd = float(row["mean"].iloc[0]), float(row["sd"].iloc[0])
            if metric in ("tn", "fp", "fn", "tp"):
                cells.append(f"{mean:.1f} $\\pm$ {sd:.1f}")
            elif metric == "selected_epoch":
                cells.append(f"{mean:.1f} $\\pm$ {sd:.1f}")
            elif metric.startswith(("f1_", "accuracy_")):
                cells.append(f"{mean:.4f}")
            else:
                cells.append(f"{mean:.4f} $\\pm$ {sd:.4f}")
        lines.append(f"{pretty[metric]} & " + " & ".join(cells) + " \\\\")
    n_runs = {p: int(summary[summary.protocol == p]["n_runs"].iloc[0]) for p in protocols}
    lines += ["\\bottomrule", "\\end{tabular}",
              "% runs per protocol: " + ", ".join(f"{p}={n}" for p, n in n_runs.items())]
    return "\n".join(lines)


def per_run_latex(df: pd.DataFrame, protocol: str) -> str:
    """Per-seed table for the appendix (confusion matrix, threshold metrics, AUC)."""

    lines = [
        "\\begin{tabular}{r rrrr rrr r r}",
        "\\toprule",
        "Seed & TN & FP & FN & TP & Precision & Recall & F1 & AUC & Epoch$^*$ \\\\",
        "\\midrule",
    ]
    for _, r in df.iterrows():
        lines.append(
            f"{int(r.seed)} & {int(r.tn)} & {int(r.fp)} & {int(r.fn)} & {int(r.tp)} & "
            f"{r.precision:.4f} & {r.recall:.4f} & {r.f1:.4f} & {r.auc:.4f} & {int(r.selected_epoch)} \\\\"
        )
    lines += ["\\bottomrule", "\\end{tabular}",
              f"% {LABELS[protocol]}; Epoch$^*$ = epoch selected on the {df.selection_set.iloc[0]} partition"]
    return "\n".join(lines)


def paired_latex(merged: pd.DataFrame) -> str:
    """Both protocols side by side, matched by seed."""

    lines = [
        "\\begin{tabular}{r rrrr r r | rrrr r r}",
        "\\toprule",
        " & \\multicolumn{6}{c|}{Baseline protocol} & \\multicolumn{6}{c}{Validity-oriented protocol} \\\\",
        "Seed & TN & FP & FN & TP & F1 & AUC & TN & FP & FN & TP & F1 & AUC \\\\",
        "\\midrule",
    ]
    for _, r in merged.iterrows():
        lines.append(
            f"{int(r.seed)} & {int(r.tn_b)} & {int(r.fp_b)} & {int(r.fn_b)} & {int(r.tp_b)} & {r.f1_b:.4f} & {r.auc_b:.4f} & "
            f"{int(r.tn_v)} & {int(r.fp_v)} & {int(r.fn_v)} & {int(r.tp_v)} & {r.f1_v:.4f} & {r.auc_v:.4f} \\\\"
        )
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\n".join(lines)


def paired_comparison(merged: pd.DataFrame) -> pd.DataFrame:
    """Paired differences (baseline − validity) per metric with t-interval and Wilcoxon test."""

    rows = []
    n = len(merged)
    for metric in ("f1", "auc", "recall", "precision", "accuracy"):
        diff = merged[f"{metric}_b"] - merged[f"{metric}_v"]
        mean, sd = mean_sd(diff)
        half_width = stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n) if n > 1 else float("nan")
        try:
            p_value = float(stats.wilcoxon(diff, zero_method="zsplit").pvalue) if np.any(diff != 0) else 1.0
        except ValueError:
            p_value = float("nan")
        rows.append({"metric": metric, "n_pairs": n, "mean_diff": mean, "sd_diff": sd,
                     "ci95_low": mean - half_width, "ci95_high": mean + half_width, "wilcoxon_p": p_value})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Figure
# ---------------------------------------------------------------------------
def epoch_curves(epochs: dict[str, pd.DataFrame], out_base: Path) -> None:
    """Two panels: training loss and selection-set F1 per epoch (mean ± SD over runs)."""

    fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.4), constrained_layout=True)
    panels = [("train_loss", "Training loss (cross-entropy)"), ("sel_f1", "F1 on the epoch-selection set")]
    for ax, (column, ylabel) in zip(axes, panels):
        for protocol, df in epochs.items():
            grouped = df.groupby("epoch")[column]
            mean, sd = grouped.mean(), grouped.std(ddof=1).fillna(0.0)
            sel = df["selection_set"].iloc[0]
            label = LABELS[protocol] + (f" (selection on {sel})" if column == "sel_f1" else "")
            ax.plot(mean.index, mean.values, STYLES[protocol], color=COLORS[protocol], linewidth=1.8, label=label)
            ax.fill_between(mean.index, mean - sd, mean + sd, color=COLORS[protocol], alpha=0.18, linewidth=0)
        ax.set_xlabel("Epoch")
        ax.set_ylabel(ylabel)
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
        ax.grid(True, color="#dddddd", linewidth=0.6)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False, fontsize=8)
    axes[0].set_yscale("log")
    fig.savefig(out_base.with_suffix(".pdf"))
    fig.savefig(out_base.with_suffix(".png"), dpi=300)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------
def consistency_report(runs: dict[str, pd.DataFrame]) -> str:
    """Human-readable audit of every run's internal consistency."""

    lines = ["SELF-CONSISTENCY REPORT", "=" * 72]
    for protocol, df in runs.items():
        mismatches = int(df["n_pred_threshold_mismatch"].sum())
        within = int(df["auc_within_bounds"].sum())
        below_trivial = int((df["f1"] < df["f1_all_malicious"]).sum())
        lines += [
            f"[{protocol}] runs={len(df)}",
            f"  argmax == (score > 0.5) on every sample: {'YES' if mismatches == 0 else f'NO ({mismatches} mismatches)'}",
            f"  logged AUC inside the bounds implied by (FPR, TPR): {within}/{len(df)} runs",
            f"  runs with F1 below the all-malicious reference ({df['f1_all_malicious'].iloc[0]:.4f}): {below_trivial}",
            f"  mean FPR={df['fpr'].mean():.4f}  mean TPR={df['recall'].mean():.4f}  "
            f"mean AUC={df['auc'].mean():.4f}  mean upper bound={df['auc_upper_bound'].mean():.4f}",
            f"  selected epoch: mean={df['selected_epoch'].mean():.1f} min={df['selected_epoch'].min()} max={df['selected_epoch'].max()}",
            "",
        ]
    return "\n".join(lines)


def numbers_for_letter(summary: pd.DataFrame, paired: pd.DataFrame | None, runs: dict[str, pd.DataFrame]) -> str:
    """Key figures pre-formatted for the point-by-point response."""

    def ms(protocol: str, metric: str) -> str:
        row = summary[(summary.protocol == protocol) & (summary.metric == metric)]
        return f"{row['mean'].iloc[0]:.4f} ± {row['sd'].iloc[0]:.4f}" if not row.empty else "n/a"

    lines = ["# Numbers for the response letter (auto-generated — verify before pasting)", ""]
    for p in runs:
        lines += [f"## {LABELS[p]} (n = {len(runs[p])} runs, seeds {runs[p].seed.min()}–{runs[p].seed.max()})",
                  f"- F1 = {ms(p, 'f1')}; AUC = {ms(p, 'auc')}; recall = {ms(p, 'recall')}; precision = {ms(p, 'precision')}; accuracy = {ms(p, 'accuracy')}",
                  f"- confusion counts (mean ± SD): TN {ms(p, 'tn')}, FP {ms(p, 'fp')}, FN {ms(p, 'fn')}, TP {ms(p, 'tp')}",
                  f"- selected epoch {ms(p, 'selected_epoch')}; all-malicious reference F1 = {runs[p]['f1_all_malicious'].iloc[0]:.4f}; random-half reference F1 = {runs[p]['f1_random_half'].iloc[0]:.4f}",
                  f"- self-consistency: {int(runs[p]['auc_within_bounds'].sum())}/{len(runs[p])} runs with AUC inside the operating-point bounds; "
                  f"{int(runs[p]['n_pred_threshold_mismatch'].sum())} argmax/threshold mismatches in total", ""]
    if paired is not None:
        f1 = paired[paired.metric == "f1"].iloc[0]
        lines += ["## Paired comparison (baseline − validity, matched seeds)",
                  f"- ΔF1 = {f1.mean_diff:+.4f} ± {f1.sd_diff:.4f} (95 % CI {f1.ci95_low:+.4f} to {f1.ci95_high:+.4f}; Wilcoxon p = {f1.wilcoxon_p:.3g}; n = {int(f1.n_pairs)})"]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
def main() -> None:
    """Command-line entry point."""

    parser = argparse.ArgumentParser(description="Aggregate instrumented re-runs into tables, figure and reports.")
    parser.add_argument("--root", default="results/instrumented")
    parser.add_argument("--out", default=None, help="Default: <root>/summary")
    args = parser.parse_args()

    root = Path(args.root)
    out = Path(args.out or root / "summary")
    out.mkdir(parents=True, exist_ok=True)

    runs: dict[str, pd.DataFrame] = {}
    epochs: dict[str, pd.DataFrame] = {}
    for protocol in PROTOCOLS:
        r, e = load_protocol(root, protocol)
        if r is not None and len(r):
            runs[protocol] = r
        if e is not None and len(e):
            epochs[protocol] = e
    if not runs:
        raise SystemExit(f"No runs.csv found under {root}/<protocol>/")

    summary = summary_table(runs)
    summary.to_csv(out / "summary_table.csv", index=False)
    (out / "summary_table.tex").write_text(summary_to_latex(summary))
    for protocol, df in runs.items():
        (out / f"per_run_{protocol}.tex").write_text(per_run_latex(df, protocol))

    paired = None
    if all(p in runs for p in PROTOCOLS):
        merged = runs["baseline"].merge(runs["validity"], on="seed", suffixes=("_b", "_v"))
        if len(merged):
            (out / "per_run_paired.tex").write_text(paired_latex(merged))
            paired = paired_comparison(merged)
            paired.to_csv(out / "paired_comparison.csv", index=False)

    if epochs:
        epoch_curves(epochs, out / "epoch_curves")
    (out / "consistency_report.txt").write_text(consistency_report(runs))
    (out / "numbers_for_letter.md").write_text(numbers_for_letter(summary, paired, runs))

    print((out / "consistency_report.txt").read_text())
    print((out / "numbers_for_letter.md").read_text())
    print(f"[INFO] Summary written to {out}")


if __name__ == "__main__":
    main()
