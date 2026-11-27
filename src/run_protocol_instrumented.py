"""Instrumented re-execution of the two DoHBrw Task-2 evaluation protocols.

Why this script exists
----------------------
The archived result files keep one summary row per Monte Carlo repetition and
nothing else. The second-round review asked for (i) the confusion matrix and the
ROC AUC of *every run* and (ii) the training loss and the validation F1 of
*every epoch*, and it pointed out that the archived threshold metrics of the
validity-oriented protocol cannot have been produced by the same model outputs
as the archived AUC. This script re-runs the two protocols **unchanged** and
adds observation only:

* ``epochs.csv``        one row per (seed, epoch): training loss, online training
                        F1, loss/F1/AUC/confusion counts on the epoch-selection
                        set, whether the epoch was selected, wall-clock time;
* ``runs.csv``          one row per seed: partition sizes, selected epoch, final
                        test confusion matrix, precision/recall/F1/accuracy/AUC,
                        trivial reference classifiers and self-consistency
                        diagnostics (see ``consistency_diagnostics``);
* ``per_sample/``       the per-sample test outputs (``y_true``, ``y_score``,
                        ``y_pred``, test row indices) of every run, so that every
                        reported number can be recomputed offline without
                        retraining;
* ``checkpoints/``      the selected model state of every run together with the
                        attention vector, selected feature indices and Min-Max
                        parameters (audit trail of the preprocessing);
* ``run_config.json``   hyper-parameters, library versions, device, git commit.

Protocol fidelity
-----------------
Data loading, sanitisation, feature selection, scaling, split, model, optimiser,
loss and epoch-selection rule are *imported from the released scripts*
(``baseline_protocol.py`` / ``validity_oriented_protocol.py``) or mirror them
line by line. In particular the training loop keeps the strict ``>`` rule when
choosing the best epoch (first best epoch wins on ties). Nothing in the
experimental design is altered.

Usage
-----
    python src/run_protocol_instrumented.py --protocol validity --data-dir data \
        --seeds 42-71 --out-dir results/instrumented/validity
    python src/run_protocol_instrumented.py --protocol baseline --data-dir data \
        --seeds 42-71 --out-dir results/instrumented/baseline

The script is restartable: seeds that already have a row in ``runs.csv`` are
skipped, and rows are flushed to disk as soon as each run finishes (useful on
Colab, where sessions can be interrupted).
"""

from __future__ import annotations

import argparse
import csv
import json
import platform
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
import torch
import torch.nn as nn
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler
from torch.utils.data import DataLoader

# The released modules must live in the same directory as this file: the whole
# point of this runner is to import the protocol steps unchanged from them.
_SRC_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(_SRC_DIR))

_RELEASED_MODULES = ("common.py", "baseline_protocol.py", "validity_oriented_protocol.py")
_missing = [name for name in _RELEASED_MODULES if not (_SRC_DIR / name).exists()]
if _missing:
    _base = "https://raw.githubusercontent.com/edsonIME/RSL_Intrusion_Detection_Encrypted_Traffic/main/src"
    sys.exit(
        "[ERROR] Released protocol module(s) not found next to this script: "
        + ", ".join(_missing)
        + f"\n        Expected in: {_SRC_DIR}"
        + "\n        Either unzip the patch at the root of the repository clone, or fetch them with:"
        + "\n          for f in " + " ".join(_RELEASED_MODULES) + "; do curl -sL -o src/$f " + _base + "/$f; done"
    )

import baseline_protocol as bp  # noqa: E402  (released baseline protocol)
import validity_oriented_protocol as vp  # noqa: E402  (released validity protocol)
from common import (  # noqa: E402
    CNNStaticAttentionBinary,
    FlowImageDataset,
    binary_metrics,
    class_counts,
    get_device,
    infer_feature_columns,
    load_task2_data,
    sanitize_numeric,
    set_seed,
    to_5x5,
)


# ---------------------------------------------------------------------------
# Configuration containers
# ---------------------------------------------------------------------------
@dataclass
class HyperParameters:
    """Training hyper-parameters. Defaults are those of the released scripts."""

    epochs: int = 50
    batch_size: int = 32
    learning_rate: float = 1e-3
    dropout: float = 0.3
    rf_estimators: int = 200


@dataclass
class Partitions:
    """Model-ready partitions of one repetition plus the preprocessing audit trail.

    ``x_sel``/``y_sel`` is the *epoch-selection set*: the validation partition in
    the validity-oriented protocol and (by design) the test partition in the
    baseline protocol. ``selection_set_name`` records which one it is.
    """

    x_train: np.ndarray
    y_train: np.ndarray
    x_sel: np.ndarray
    y_sel: np.ndarray
    x_test: np.ndarray
    y_test: np.ndarray
    test_indices: np.ndarray
    attention: np.ndarray
    top_indices: np.ndarray
    top_columns: list[str]
    scaler_min: np.ndarray
    scaler_max: np.ndarray
    selection_set_name: str
    val_counts: dict[str, int] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Partition preparation (delegates to the released protocol functions)
# ---------------------------------------------------------------------------
def _split_indices_like_released(
    y: np.ndarray, seed: int, protocol: str
) -> np.ndarray:
    """Reproduce the released split on *row indices* and return the test indices.

    ``train_test_split`` depends only on ``random_state``, the number of samples
    and the stratification labels, so splitting ``np.arange(n)`` with the same
    arguments yields exactly the rows the released functions put in the test set.
    The caller asserts this equality, so the audit trail cannot silently drift
    from the protocol.
    """

    indices = np.arange(len(y))
    if protocol == "validity":
        _, idx_temp, _, y_temp = train_test_split(
            indices, y, test_size=0.30, random_state=seed, stratify=y
        )
        _, idx_test, _, _ = train_test_split(
            idx_temp, y_temp, test_size=0.50, random_state=seed, stratify=y_temp
        )
        return idx_test
    if protocol == "baseline":
        _, idx_test, _, _ = train_test_split(
            indices, y, test_size=0.20, random_state=seed, stratify=y
        )
        return idx_test
    raise ValueError(f"Unknown protocol: {protocol}")


def prepare_validity_partitions(
    x: np.ndarray,
    y: np.ndarray,
    feature_columns: list[str],
    seed: int,
    hp: HyperParameters,
) -> Partitions:
    """Validity-oriented protocol: 70/15/15 split; RF selection and Min-Max on train only."""

    # --- released protocol steps (unchanged) ---------------------------------
    x_train, y_train, x_val, y_val, x_test, y_test = vp.split_70_15_15(x, y, seed)
    top_columns, top_indices, attention = vp.select_top25_on_train(
        x_train, y_train, feature_columns, seed, hp.rf_estimators
    )
    x_train_25 = x_train[:, top_indices]
    x_val_25 = x_val[:, top_indices]
    x_test_25 = x_test[:, top_indices]
    x_train_s, x_val_s, x_test_s = vp.scale_on_train(x_train_25, x_val_25, x_test_25)

    # --- audit trail only (does not feed the model) --------------------------
    test_indices = _split_indices_like_released(y, seed, "validity")
    assert np.array_equal(x[test_indices], x_test) and np.array_equal(
        y[test_indices], y_test
    ), "Index reconstruction diverged from the released split."
    scaler = MinMaxScaler().fit(x_train_25)  # same fit as inside scale_on_train

    return Partitions(
        x_train=to_5x5(x_train_s),
        y_train=y_train,
        x_sel=to_5x5(x_val_s),
        y_sel=y_val,
        x_test=to_5x5(x_test_s),
        y_test=y_test,
        test_indices=test_indices,
        attention=attention,
        top_indices=np.asarray(top_indices),
        top_columns=list(top_columns),
        scaler_min=scaler.data_min_,
        scaler_max=scaler.data_max_,
        selection_set_name="val",
        val_counts=class_counts(y_val, "val"),
    )


def prepare_baseline_partitions(
    df: pd.DataFrame,
    y: np.ndarray,
    feature_columns: list[str],
    seed: int,
    hp: HyperParameters,
) -> Partitions:
    """Baseline protocol: RF selection and Min-Max on the full data, then 80/20 split."""

    # --- released protocol steps (unchanged) ---------------------------------
    top_columns, attention = bp.select_top25_before_split(
        df, feature_columns, seed, hp.rf_estimators
    )
    x_img = bp.scale_before_split(df, top_columns)
    x_train, x_test, y_train, y_test = bp.split_80_20(x_img, y, seed)

    # --- audit trail only -----------------------------------------------------
    test_indices = _split_indices_like_released(y, seed, "baseline")
    assert np.array_equal(x_img[test_indices], x_test) and np.array_equal(
        y[test_indices], y_test
    ), "Index reconstruction diverged from the released split."
    top_indices = np.asarray([feature_columns.index(c) for c in top_columns])
    scaler = MinMaxScaler().fit(df[top_columns].values)

    return Partitions(
        x_train=x_train,
        y_train=y_train,
        x_sel=x_test,  # the baseline selects epochs on the test partition by design
        y_sel=y_test,
        x_test=x_test,
        y_test=y_test,
        test_indices=test_indices,
        attention=attention,
        top_indices=top_indices,
        top_columns=list(top_columns),
        scaler_min=scaler.data_min_,
        scaler_max=scaler.data_max_,
        selection_set_name="test",
        val_counts={"val_n": 0, "val_benign": 0, "val_malicious": 0},
    )


# ---------------------------------------------------------------------------
# Evaluation helpers
# ---------------------------------------------------------------------------
@torch.no_grad()
def predict(
    model: nn.Module, loader: DataLoader, device: torch.device
) -> tuple[np.ndarray, np.ndarray, np.ndarray, float, list[float]]:
    """Run the model in eval mode and return (y_true, y_pred, y_score, mean CE loss, batch times).

    ``y_pred`` is ``argmax`` over the two logits and ``y_score`` is the softmax
    probability of the malicious class, exactly as in the released scripts. Both
    are derived from the same logits, so ``y_pred == (y_score > 0.5)`` must hold
    (up to exact ties); ``consistency_diagnostics`` verifies it on every run.
    """

    model.eval()
    loss_sum = nn.CrossEntropyLoss(reduction="sum")
    y_true: list[np.ndarray] = []
    y_pred: list[np.ndarray] = []
    y_score: list[np.ndarray] = []
    total_loss = 0.0
    batch_times: list[float] = []

    for x_batch, y_batch in loader:
        start = time.time()
        x_batch = x_batch.to(device)
        logits = model(x_batch)
        total_loss += float(loss_sum(logits, y_batch.to(device)).item())
        y_score.append(torch.softmax(logits, dim=1)[:, 1].cpu().numpy())
        y_pred.append(torch.argmax(logits, dim=1).cpu().numpy())
        batch_times.append(time.time() - start)
        y_true.append(y_batch.numpy())

    y_true_arr = np.concatenate(y_true).astype(int)
    return (
        y_true_arr,
        np.concatenate(y_pred).astype(int),
        np.concatenate(y_score).astype(np.float64),
        total_loss / max(len(y_true_arr), 1),
        batch_times,
    )


def trivial_references(y: np.ndarray) -> dict[str, float]:
    """Reference values of label-independent classifiers on the given partition.

    * ``f1_all_malicious``: every flow predicted malicious (the majority class);
    * ``f1_random_half``: positive predicted independently with probability 0.5
      (expected value); this is the value the archived validity-oriented F1 matched;
    * ``accuracy_majority``: accuracy of the all-malicious classifier.
    """

    positives = float(np.sum(y == 1))
    negatives = float(np.sum(y == 0))
    return {
        "f1_all_malicious": 2 * positives / (2 * positives + negatives),
        "f1_random_half": positives / (1.5 * positives + 0.5 * negatives),
        "accuracy_majority": positives / (positives + negatives),
    }


def consistency_diagnostics(
    y_pred: np.ndarray, y_score: np.ndarray, metrics: dict[str, float | int]
) -> dict[str, float | int | bool]:
    """Self-consistency checks between the threshold metrics and the ROC AUC.

    1. ``n_pred_threshold_mismatch``: number of samples where ``argmax`` disagrees
       with ``score > 0.5`` (must be 0 apart from exact ties at 0.5).
    2. ``auc_lower_bound`` / ``auc_upper_bound``: any ROC curve through the
       observed operating point (FPR, TPR) has an area within
       ``[TPR * (1 - FPR), 1 - FPR * (1 - TPR)]``; the logged AUC must lie inside.
       (For FPR = TPR = 0.5 the upper bound is 0.75 — the figure quoted by the
       reviewer.)
    """

    tpr = float(metrics["recall"])
    denominator = float(metrics["fp"] + metrics["tn"])
    fpr = float(metrics["fp"]) / denominator if denominator else 0.0
    auc = float(metrics["auc"])
    lower = tpr * (1.0 - fpr)
    upper = 1.0 - fpr * (1.0 - tpr)
    mismatch = int(np.sum((y_score > 0.5).astype(int) != y_pred))
    return {
        "fpr": fpr,
        "n_pred_threshold_mismatch": mismatch,
        "auc_lower_bound": lower,
        "auc_upper_bound": upper,
        "auc_within_bounds": bool(lower - 1e-9 <= auc <= upper + 1e-9),
    }


# ---------------------------------------------------------------------------
# Training (mirrors the released loops; adds logging only)
# ---------------------------------------------------------------------------
def train_one_run(
    parts: Partitions,
    protocol: str,
    seed: int,
    hp: HyperParameters,
    device: torch.device,
    epoch_writer: csv.DictWriter,
    epoch_file,
    log_test_per_epoch: bool,
) -> tuple[dict[str, float | int | str | bool], dict[str, np.ndarray], dict]:
    """Train one repetition and return (run row, per-sample test outputs, best state)."""

    set_seed(seed)  # identical seeding point to the released scripts

    train_loader = DataLoader(
        FlowImageDataset(parts.x_train, parts.y_train),
        batch_size=hp.batch_size,
        shuffle=True,
    )
    sel_loader = DataLoader(
        FlowImageDataset(parts.x_sel, parts.y_sel),
        batch_size=hp.batch_size,
        shuffle=False,
    )
    test_loader = DataLoader(
        FlowImageDataset(parts.x_test, parts.y_test),
        batch_size=hp.batch_size,
        shuffle=False,
    )

    model = CNNStaticAttentionBinary(
        num_features=25, dropout=hp.dropout, attention_weights=parts.attention
    ).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=hp.learning_rate)
    loss_function = nn.CrossEntropyLoss()

    best_sel_f1 = -1.0
    best_epoch = -1
    best_state: dict | None = None
    epoch_times: list[float] = []

    for epoch in range(1, hp.epochs + 1):
        epoch_start = time.time()

        # ---- training pass (identical to the released loop) -----------------
        model.train()
        running_loss = 0.0
        observed = 0
        online_true: list[np.ndarray] = []
        online_pred: list[np.ndarray] = []

        for x_batch, y_batch in train_loader:
            x_batch = x_batch.to(device)
            y_batch = y_batch.to(device)

            optimizer.zero_grad(set_to_none=True)
            logits = model(x_batch)
            loss = loss_function(logits, y_batch)
            loss.backward()
            optimizer.step()

            running_loss += float(loss.item()) * x_batch.size(0)
            observed += x_batch.size(0)
            # Online training F1: predictions made during the training pass
            # (dropout active). Cheap, and informative about convergence.
            online_pred.append(torch.argmax(logits.detach(), dim=1).cpu().numpy())
            online_true.append(y_batch.cpu().numpy())

        train_loss = running_loss / max(observed, 1)
        train_f1_online = float(
            f1_score(np.concatenate(online_true), np.concatenate(online_pred), average="binary")
        )

        # ---- epoch-selection set (val for validity, test for baseline) ------
        sel_true, sel_pred, sel_score, sel_loss, _ = predict(model, sel_loader, device)
        sel_metrics = binary_metrics(sel_true, sel_pred, sel_score)
        sel_f1 = float(sel_metrics["f1"])

        is_best = sel_f1 > best_sel_f1  # strict '>' as in the released scripts
        if is_best:
            best_sel_f1 = sel_f1
            best_epoch = epoch
            best_state = {
                name: value.detach().cpu().clone()
                for name, value in model.state_dict().items()
            }

        epoch_duration = time.time() - epoch_start
        epoch_times.append(epoch_duration)

        row: dict[str, float | int | str | bool] = {
            "protocol": protocol,
            "seed": seed,
            "epoch": epoch,
            "train_loss": train_loss,
            "train_f1_online": train_f1_online,
            "selection_set": parts.selection_set_name,
            "sel_loss": sel_loss,
            "sel_f1": sel_f1,
            "sel_auc": sel_metrics["auc"],
            "sel_tn": sel_metrics["tn"],
            "sel_fp": sel_metrics["fp"],
            "sel_fn": sel_metrics["fn"],
            "sel_tp": sel_metrics["tp"],
            "is_best_so_far": is_best,
            "epoch_time_s": epoch_duration,
        }

        # Optional: test-set trajectory for diagnosis only. It never influences
        # epoch selection. Off by default to keep the protocol narrative clean.
        if log_test_per_epoch and parts.selection_set_name != "test":
            t_true, t_pred, t_score, t_loss, _ = predict(model, test_loader, device)
            t_metrics = binary_metrics(t_true, t_pred, t_score)
            row.update(
                {"test_loss_epoch": t_loss, "test_f1_epoch": t_metrics["f1"], "test_auc_epoch": t_metrics["auc"]}
            )

        epoch_writer.writerow(row)
        epoch_file.flush()
        print(
            f"[{protocol} | seed {seed} | epoch {epoch:03d}] train_loss={train_loss:.4f} "
            f"{parts.selection_set_name}_f1={sel_f1:.4f} best={best_sel_f1:.4f}@{best_epoch:03d} "
            f"time={epoch_duration:.1f}s"
        )

    if best_state is not None:
        model.load_state_dict(best_state)

    # ---- final evaluation of the selected state on the test partition -------
    y_true, y_pred, y_score, test_loss, test_batch_times = predict(model, test_loader, device)
    metrics = binary_metrics(y_true, y_pred, y_score)

    run_row: dict[str, float | int | str | bool] = {
        "protocol": protocol,
        "seed": seed,
        **class_counts(parts.y_train, "train"),
        **parts.val_counts,
        **class_counts(parts.y_test, "test"),
        "selection_set": parts.selection_set_name,
        "selected_epoch": best_epoch,
        "best_selection_f1": best_sel_f1,
        "test_loss": test_loss,
        **metrics,
        **consistency_diagnostics(y_pred, y_score, metrics),
        **trivial_references(y_true),
        "train_time_total": float(np.sum(epoch_times)),
        "test_time_total": float(np.sum(test_batch_times)),
        "train_time_epoch_mean": float(np.mean(epoch_times)),
        "train_time_epoch_std_in_run": float(np.std(epoch_times)),
        "test_time_batch_mean": float(np.mean(test_batch_times)),
        "test_time_batch_std_in_run": float(np.std(test_batch_times)),
    }
    per_sample = {
        "y_true": y_true,
        "y_pred": y_pred,
        "y_score": y_score,
        "test_indices": parts.test_indices,
    }
    return run_row, per_sample, best_state or {}


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------
def parse_seeds(text: str) -> list[int]:
    """Parse ``"42-71"`` or ``"42,43,50"`` into a sorted list of seeds."""

    seeds: set[int] = set()
    for token in text.split(","):
        token = token.strip()
        if "-" in token:
            low, high = (int(part) for part in token.split("-"))
            seeds.update(range(low, high + 1))
        elif token:
            seeds.add(int(token))
    return sorted(seeds)


def completed_seeds(runs_path: Path) -> set[int]:
    """Seeds that already have a finished row in ``runs.csv`` (for restarts)."""

    if not runs_path.exists():
        return set()
    return set(pd.read_csv(runs_path)["seed"].astype(int).tolist())


def git_commit() -> str | None:
    """Return the current git commit hash when the code is run inside a clone."""

    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL, text=True
        ).strip()
    except Exception:  # noqa: BLE001 - not inside a git checkout
        return None


def write_run_config(out_dir: Path, args: argparse.Namespace, hp: HyperParameters, device: torch.device) -> None:
    """Persist everything needed to interpret the results later."""

    config = {
        "protocol": args.protocol,
        "seeds": args.seeds,
        "hyper_parameters": hp.__dict__,
        "log_test_per_epoch": args.log_test_per_epoch,
        "device": str(device),
        "device_name": torch.cuda.get_device_name(0) if device.type == "cuda" else platform.processor(),
        "python": sys.version.split()[0],
        "torch": torch.__version__,
        "cuda": torch.version.cuda,
        "scikit_learn": sklearn.__version__,
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "git_commit": git_commit(),
        "command": " ".join(sys.argv),
        "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    (out_dir / "run_config.json").write_text(json.dumps(config, indent=2))


def append_row(path: Path, row: dict) -> None:
    """Append one dictionary as a CSV row, writing the header if the file is new."""

    is_new = not path.exists()
    with path.open("a", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(row.keys()))
        if is_new:
            writer.writeheader()
        writer.writerow(row)


EPOCH_FIELDS = [
    "protocol", "seed", "epoch", "train_loss", "train_f1_online", "selection_set",
    "sel_loss", "sel_f1", "sel_auc", "sel_tn", "sel_fp", "sel_fn", "sel_tp",
    "is_best_so_far", "epoch_time_s", "test_loss_epoch", "test_f1_epoch", "test_auc_epoch",
]


def main() -> None:
    """Command-line entry point."""

    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--protocol", choices=["baseline", "validity"], required=True)
    parser.add_argument("--data-dir", default="data", help="Folder with l2-benign.csv and l2-malicious.csv")
    parser.add_argument("--out-dir", default=None, help="Default: results/instrumented/<protocol>")
    parser.add_argument("--seeds", default="42-71", help='Range "42-71" or list "42,43,50"')
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--learning-rate", type=float, default=1e-3)
    parser.add_argument("--dropout", type=float, default=0.3)
    parser.add_argument("--rf-estimators", type=int, default=200)
    parser.add_argument("--log-test-per-epoch", action="store_true",
                        help="Also log test loss/F1/AUC per epoch (diagnosis only; validity protocol)")
    parser.add_argument("--no-checkpoints", action="store_true", help="Do not save model states")
    parser.add_argument("--no-resume", action="store_true", help="Re-run seeds already present in runs.csv")
    args = parser.parse_args()

    hp = HyperParameters(
        epochs=args.epochs,
        batch_size=args.batch_size,
        learning_rate=args.learning_rate,
        dropout=args.dropout,
        rf_estimators=args.rf_estimators,
    )
    out_dir = Path(args.out_dir or f"results/instrumented/{args.protocol}")
    (out_dir / "per_sample").mkdir(parents=True, exist_ok=True)
    (out_dir / "checkpoints").mkdir(parents=True, exist_ok=True)
    device = get_device()
    write_run_config(out_dir, args, hp, device)

    # Load and sanitise the data once (same steps as the released scripts).
    print("[INFO] Loading Task-2 CSV files...")
    df = load_task2_data(args.data_dir)
    feature_columns = infer_feature_columns(df)
    sanitize_numeric(df, feature_columns)
    x = df[feature_columns].values
    y = df["target"].values.astype(int)
    totals = class_counts(y, "total")
    print(f"[INFO] n={totals['total_n']} benign={totals['total_benign']} malicious={totals['total_malicious']} device={device}")

    runs_path = out_dir / "runs.csv"
    epochs_path = out_dir / "epochs.csv"
    done = set() if args.no_resume else completed_seeds(runs_path)
    seeds = [seed for seed in parse_seeds(args.seeds) if seed not in done]
    if done:
        print(f"[INFO] Skipping {len(done)} completed seed(s): {sorted(done)}")

    epochs_is_new = not epochs_path.exists()
    with epochs_path.open("a", newline="") as epoch_file:
        epoch_writer = csv.DictWriter(epoch_file, fieldnames=EPOCH_FIELDS, extrasaction="ignore")
        if epochs_is_new:
            epoch_writer.writeheader()

        for position, seed in enumerate(seeds, start=1):
            print("\n" + "=" * 72)
            print(f" {args.protocol.upper()} RUN {position}/{len(seeds)} | SEED {seed}")
            print("=" * 72)

            if args.protocol == "validity":
                parts = prepare_validity_partitions(x, y, feature_columns, seed, hp)
            else:
                parts = prepare_baseline_partitions(df, y, feature_columns, seed, hp)

            run_row, per_sample, best_state = train_one_run(
                parts, args.protocol, seed, hp, device, epoch_writer, epoch_file, args.log_test_per_epoch
            )
            run_row.update(totals)

            # Persist everything for this seed before moving on.
            np.savez_compressed(
                out_dir / "per_sample" / f"seed_{seed}.npz",
                selected_epoch=run_row["selected_epoch"],
                **per_sample,
            )
            if not args.no_checkpoints:
                torch.save(
                    {
                        "state_dict": best_state,
                        "attention": parts.attention,
                        "top_indices": parts.top_indices,
                        "top_columns": parts.top_columns,
                        "scaler_min": parts.scaler_min,
                        "scaler_max": parts.scaler_max,
                        "selected_epoch": run_row["selected_epoch"],
                        "seed": seed,
                        "protocol": args.protocol,
                    },
                    out_dir / "checkpoints" / f"seed_{seed}.pt",
                )
            append_row(runs_path, run_row)

            print(
                f"[RUN RESULT] seed={seed} epoch*={run_row['selected_epoch']} "
                f"F1={run_row['f1']:.4f} AUC={run_row['auc']:.4f} "
                f"TN={run_row['tn']} FP={run_row['fp']} FN={run_row['fn']} TP={run_row['tp']} | "
                f"pred/threshold mismatches={run_row['n_pred_threshold_mismatch']} "
                f"AUC within bounds={run_row['auc_within_bounds']}"
            )

    if runs_path.exists():
        results = pd.read_csv(runs_path)
        print(
            f"\n[SUMMARY] {args.protocol}: n={len(results)} "
            f"F1={results['f1'].mean():.4f}±{results['f1'].std(ddof=1):.4f} "
            f"AUC={results['auc'].mean():.4f}±{results['auc'].std(ddof=1):.4f} "
            f"| all runs consistent: {bool(results['auc_within_bounds'].all())}"
        )
    print(f"[INFO] Outputs written under: {out_dir}")


if __name__ == "__main__":
    main()
