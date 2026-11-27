"""Figure for Section 7.2: training loss and F1 per epoch (mean ± SD over 30 seeds), both protocols.

Panel A: training cross-entropy (log scale).
Panel B: F1 on the epoch-selection set (baseline: test; validity-oriented: validation) and, for the
validity-oriented protocol, F1 on the held-out test partition (never used for selection).

Usage::

    python analysis/make_figure.py results/instrumented figures

Writes ``fig_epoch_curves.pdf`` and ``fig_epoch_curves.png`` (300 dpi) into the output folder.
"""
import sys, os, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.ticker as mt
if len(sys.argv) != 3:
    sys.exit("usage: python analysis/make_figure.py <results/instrumented> <output folder>")
root, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
eb = pd.read_csv(f"{root}/baseline/epochs.csv"); ev = pd.read_csv(f"{root}/validity/epochs.csv")
rb = pd.read_csv(f"{root}/baseline/runs.csv"); rv = pd.read_csv(f"{root}/validity/runs.csv")
C = {"b": "#0072B2", "v": "#D55E00", "vt": "#009E73"}
plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "legend.fontsize": 8})
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 2.9), constrained_layout=True)
def band(ax, df, col, color, ls, label, lw=1.6):
    g = df.groupby("epoch")[col]; m, s = g.mean(), g.std(ddof=1)
    ax.plot(m.index, m.values, ls, color=color, lw=lw, label=label)
    ax.fill_between(m.index, m - s, m + s, color=color, alpha=0.15, lw=0)
band(ax1, eb, "train_loss", C["b"], "-", "Baseline protocol")
band(ax1, ev, "train_loss", C["v"], "--", "Validity-oriented protocol")
ax1.set_yscale("log"); ax1.set_ylabel("Training loss (cross-entropy, log scale)"); ax1.set_xlabel("Epoch")
band(ax2, eb, "sel_f1", C["b"], "-", "Baseline: test partition (selection set)")
band(ax2, ev, "sel_f1", C["v"], "--", "Validity-oriented: validation (selection set)")
band(ax2, ev, "test_f1_epoch", C["vt"], ":", "Validity-oriented: held-out test", lw=1.8)
ax2.set_ylim(0.9895, 1.0005); ax2.set_ylabel("F1-score"); ax2.set_xlabel("Epoch")
# selected-epoch distribution as rug marks at the bottom of panel B
ax2.plot(rb.selected_epoch, np.full(len(rb), 0.9899), "|", color=C["b"], ms=6, mew=1, alpha=0.8)
ax2.plot(rv.selected_epoch, np.full(len(rv), 0.9903), "|", color=C["v"], ms=6, mew=1, alpha=0.8)
ax2.annotate("selected epochs\n(one tick per seed)", xy=(1, 0.9898), fontsize=7, color="#555555")
for ax, tag in ((ax1, "(a)"), (ax2, "(b)")):
    ax.xaxis.set_major_locator(mt.MaxNLocator(integer=True)); ax.grid(True, color="#e3e3e3", lw=0.6); ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper right") if ax is ax1 else ax.legend(frameon=False, loc="center right", bbox_to_anchor=(1.0, 0.42)); ax.text(-0.12, 1.02, tag, transform=ax.transAxes, fontsize=10, fontweight="bold")
fig.savefig(f"{out}/fig_epoch_curves.pdf"); fig.savefig(f"{out}/fig_epoch_curves.png", dpi=300)
print("saved", out)
