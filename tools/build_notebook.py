"""Build notebooks/03_instrumented_rerun.ipynb (thin wrapper around the two scripts).

Run once from the repository root: ``python build_notebook.py``. Kept as a script
so that the notebook JSON is reproducible and free of stale outputs.
"""

from __future__ import annotations

import json
from pathlib import Path


def md(text: str) -> dict:
    """Markdown cell."""

    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n").splitlines(keepends=True)}


def code(text: str) -> dict:
    """Code cell without outputs."""

    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": text.strip("\n").splitlines(keepends=True)}


CELLS = [
    md("""
# Instrumented re-execution of the two evaluation protocols (Section 7.2)

This notebook re-runs the **unchanged** baseline and validity-oriented protocols of the
DoHBrw Task-2 case study with the logging requested in the second review round:

* per **epoch**: training loss, online training F1, loss / F1 / AUC / confusion counts on
  the epoch-selection set (validation partition for the validity-oriented protocol, test
  partition for the baseline), selected-epoch flag, wall-clock time;
* per **run**: partition sizes, selected epoch, final test confusion matrix (TN/FP/FN/TP),
  precision, recall, F1, accuracy, ROC AUC, trivial reference classifiers and
  self-consistency diagnostics (argmax vs. threshold rule; AUC inside the bounds implied by
  the operating point);
* per-sample test outputs (`y_true`, `y_score`, `y_pred`) and the selected model state of
  every run, so that every number can be recomputed offline.

All experimental logic is imported from `src/baseline_protocol.py`,
`src/validity_oriented_protocol.py` and `src/common.py`; the wrapper only adds observation.
"""),
    md("## 1. Environment"),
    code("""
# On Google Colab: clone the repository and install the pinned dependencies.
# Locally: skip the clone and run the notebook from the repository root.
import os, sys, pathlib

IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    if not pathlib.Path("RSL_Intrusion_Detection_Encrypted_Traffic").exists():
        !git clone https://github.com/edsonIME/RSL_Intrusion_Detection_Encrypted_Traffic.git
    %cd RSL_Intrusion_Detection_Encrypted_Traffic
    !pip install -q -r requirements.txt

import torch
print("torch", torch.__version__, "| CUDA available:", torch.cuda.is_available(),
      "|", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU")
"""),
    md("""
## 2. Data location

`DATA_DIR` must contain the two DoHlyzer Layer-2 files of CIRA-CIC-DoHBrw-2020:
`l2-benign.csv` and `l2-malicious.csv`. On Colab, mount Google Drive and point to the folder.
"""),
    code("""
# Set this to the folder that holds l2-benign.csv and l2-malicious.csv.
DATA_DIR = "data"            # e.g. "/content/drive/MyDrive/DoHBrw2020" on Colab

# if IN_COLAB:
#     from google.colab import drive
#     drive.mount("/content/drive")

assert pathlib.Path(DATA_DIR, "l2-benign.csv").exists(), "l2-benign.csv not found in DATA_DIR"
assert pathlib.Path(DATA_DIR, "l2-malicious.csv").exists(), "l2-malicious.csv not found in DATA_DIR"
"""),
    md("""
## 3. (Optional) one-minute smoke test on synthetic data

Verifies the whole pipeline on a CPU before launching the long campaign. The synthetic
files are **not** the real data and must never be used for reported results.
"""),
    code("""
!python src/make_synthetic_smoke_data.py --out-dir data_smoke
!python src/run_protocol_instrumented.py --protocol validity --data-dir data_smoke --seeds 42-43 --epochs 2 --rf-estimators 20 --out-dir results/smoke/validity
!python src/run_protocol_instrumented.py --protocol baseline --data-dir data_smoke --seeds 42-43 --epochs 2 --rf-estimators 20 --out-dir results/smoke/baseline
!python src/aggregate_results.py --root results/smoke
"""),
    md("""
## 4. Full campaign (30 matched repetitions, seeds 42–71)

Both commands are restartable: seeds already present in `runs.csv` are skipped, so an
interrupted Colab session can simply re-run the cell. Expect roughly 14 min per run for the
validity-oriented protocol and 38 min per run for the baseline on the hardware used for the
archived results (wall-clock times are logged per epoch and per run).

`--log-test-per-epoch` additionally records the test-set trajectory of the validity-oriented
protocol for diagnosis only; it never influences epoch selection.
"""),
    code("""
!python src/run_protocol_instrumented.py --protocol validity --data-dir "$DATA_DIR" --seeds 42-71 \\
    --out-dir results/instrumented/validity --log-test-per-epoch
"""),
    code("""
!python src/run_protocol_instrumented.py --protocol baseline --data-dir "$DATA_DIR" --seeds 42-71 \\
    --out-dir results/instrumented/baseline
"""),
    md("""
## 5. Tables, figure and consistency report

Produces, under `results/instrumented/summary/`: `summary_table.tex` (mean ± SD per protocol),
`per_run_<protocol>.tex` and `per_run_paired.tex` (one row per seed — the per-run report
requested by Reviewer 2), `paired_comparison.csv`, `epoch_curves.pdf/.png` (training loss and
selection-set F1 per epoch, mean ± SD), `consistency_report.txt` and `numbers_for_letter.md`.
"""),
    code("""
!python src/aggregate_results.py --root results/instrumented

from IPython.display import Image, display
display(Image("results/instrumented/summary/epoch_curves.png", width=900))
print(open("results/instrumented/summary/numbers_for_letter.md").read())
"""),
    md("""
## 6. Recomputing any metric offline (no retraining)

Every run keeps its per-sample outputs; the cell below shows how to recompute the
confusion matrix and the AUC of one run from them.
"""),
    code("""
import numpy as np
from sklearn.metrics import confusion_matrix, roc_auc_score, f1_score

run = np.load("results/instrumented/validity/per_sample/seed_42.npz")
y_true, y_score, y_pred = run["y_true"], run["y_score"], run["y_pred"]
print("selected epoch:", int(run["selected_epoch"]))
print("confusion matrix [[TN, FP], [FN, TP]]:\\n", confusion_matrix(y_true, y_pred, labels=[0, 1]))
print("AUC = %.4f | F1 = %.4f" % (roc_auc_score(y_true, y_score), f1_score(y_true, y_pred)))
print("argmax == (score > 0.5) for all samples:", bool(np.all(y_pred == (y_score > 0.5))))
"""),
]

NOTEBOOK = {
    "cells": CELLS,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

if __name__ == "__main__":
    out = Path("notebooks/03_instrumented_rerun.ipynb")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(NOTEBOOK, indent=1, ensure_ascii=False))
    print(f"[INFO] wrote {out}")
