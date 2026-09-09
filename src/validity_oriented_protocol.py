"""Run the validity-oriented protocol for the DoHBrw Task-2 case study."""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler
from torch.utils.data import DataLoader

from common import (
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


def split_70_15_15(
    x: np.ndarray,
    y: np.ndarray,
    seed: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Create the stratified 70/15/15 train/validation/test split."""

    x_train, x_temp, y_train, y_temp = train_test_split(
        x,
        y,
        test_size=0.30,
        random_state=seed,
        stratify=y,
    )

    x_val, x_test, y_val, y_test = train_test_split(
        x_temp,
        y_temp,
        test_size=0.50,
        random_state=seed,
        stratify=y_temp,
    )

    return x_train, y_train, x_val, y_val, x_test, y_test


def select_top25_on_train(
    x_train: np.ndarray,
    y_train: np.ndarray,
    feature_columns: list[str],
    seed: int,
    rf_estimators: int,
) -> tuple[list[str], np.ndarray, np.ndarray]:
    """Fit Random Forest on training data and return the top-25 features."""

    rf = RandomForestClassifier(
        n_estimators=rf_estimators,
        random_state=seed,
        n_jobs=-1,
    )
    rf.fit(x_train, y_train)

    importances = rf.feature_importances_
    top_indices = np.argsort(importances)[::-1][:25]
    top_columns = [feature_columns[index] for index in top_indices]

    attention = importances[top_indices].astype(np.float32)
    attention = np.clip(attention, 1e-8, None)
    attention = attention / attention.sum()

    return top_columns, top_indices, attention


def scale_on_train(
    x_train: np.ndarray,
    x_val: np.ndarray,
    x_test: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Fit Min-Max scaling on training data and transform validation/test."""

    scaler = MinMaxScaler()
    scaler.fit(x_train)

    return (
        scaler.transform(x_train),
        scaler.transform(x_val),
        scaler.transform(x_test),
    )


def train_and_evaluate(
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
    x_test: np.ndarray,
    y_test: np.ndarray,
    attention: np.ndarray,
    seed: int,
    epochs: int,
    batch_size: int,
    learning_rate: float,
    dropout: float,
    verbose_epochs: bool,
) -> dict[str, float | int]:
    """Train using validation-set F1 for epoch selection and test once at the end."""

    set_seed(seed)
    device = get_device()

    train_loader = DataLoader(
        FlowImageDataset(x_train, y_train),
        batch_size=batch_size,
        shuffle=True,
    )
    val_loader = DataLoader(
        FlowImageDataset(x_val, y_val),
        batch_size=batch_size,
        shuffle=False,
    )
    test_loader = DataLoader(
        FlowImageDataset(x_test, y_test),
        batch_size=batch_size,
        shuffle=False,
    )

    model = CNNStaticAttentionBinary(
        num_features=25,
        dropout=dropout,
        attention_weights=attention,
    ).to(device)

    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    loss_function = nn.CrossEntropyLoss()

    best_val_f1 = -1.0
    best_state = None
    epoch_times: list[float] = []

    for epoch in range(1, epochs + 1):
        epoch_start = time.time()

        model.train()
        running_loss = 0.0
        observed = 0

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

        train_loss = running_loss / max(observed, 1)

        # The validity-oriented protocol uses the validation partition for epoch selection.
        model.eval()
        y_true_val: list[int] = []
        y_pred_val: list[int] = []

        with torch.no_grad():
            for x_batch, y_batch in val_loader:
                x_batch = x_batch.to(device)
                logits = model(x_batch)
                prediction = torch.argmax(logits, dim=1).cpu().numpy()

                y_pred_val.extend(prediction.tolist())
                y_true_val.extend(y_batch.numpy().tolist())

        val_f1 = f1_score(y_true_val, y_pred_val, average="binary")

        if val_f1 > best_val_f1:
            best_val_f1 = val_f1
            best_state = {
                name: value.detach().cpu().clone()
                for name, value in model.state_dict().items()
            }

        epoch_duration = time.time() - epoch_start
        epoch_times.append(epoch_duration)

        if verbose_epochs:
            print(
                f"[EPOCH {epoch:03d}] train_loss={train_loss:.4f} | "
                f"val_f1={val_f1:.4f} | best_val_f1={best_val_f1:.4f} | "
                f"time={epoch_duration:.2f}s"
            )

    if best_state is not None:
        model.load_state_dict(best_state)

    # The held-out test partition is evaluated only after model selection is complete.
    model.eval()
    y_true: list[int] = []
    y_pred: list[int] = []
    y_score: list[float] = []
    test_batch_times: list[float] = []

    with torch.no_grad():
        for x_batch, y_batch in test_loader:
            batch_start = time.time()

            x_batch = x_batch.to(device)
            logits = model(x_batch)
            positive_score = torch.softmax(logits, dim=1)[:, 1].cpu().numpy()
            prediction = torch.argmax(logits, dim=1).cpu().numpy()

            test_batch_times.append(time.time() - batch_start)
            y_score.extend(positive_score.tolist())
            y_pred.extend(prediction.tolist())
            y_true.extend(y_batch.numpy().tolist())

    metrics = binary_metrics(y_true, y_pred, y_score)
    metrics.update(
        {
            "train_time_total": float(np.sum(epoch_times)),
            "test_time_total": float(np.sum(test_batch_times)),
            "train_time_epoch_mean": float(np.mean(epoch_times)),
            "train_time_epoch_std_in_run": float(np.std(epoch_times)),
            "test_time_batch_mean": float(np.mean(test_batch_times)),
            "test_time_batch_std_in_run": float(np.std(test_batch_times)),
        }
    )

    return metrics


def run_experiment(
    data_dir: str | Path,
    output: str | Path,
    runs: int = 30,
    base_seed: int = 42,
    epochs: int = 50,
    batch_size: int = 32,
    learning_rate: float = 1e-3,
    dropout: float = 0.3,
    rf_estimators: int = 200,
    verbose_epochs: bool = False,
) -> pd.DataFrame:
    """Execute all Monte Carlo repetitions of the validity-oriented protocol."""

    print("[INFO] Loading Task-2 CSV files once...")
    df = load_task2_data(data_dir)
    feature_columns = infer_feature_columns(df)
    sanitize_numeric(df, feature_columns)

    x = df[feature_columns].values
    y = df["target"].values.astype(int)
    total_counts = class_counts(y, "total")

    print(
        "[INFO] Dataset: "
        f"n={total_counts['total_n']}, "
        f"benign={total_counts['total_benign']}, "
        f"malicious={total_counts['total_malicious']}"
    )

    all_results: list[dict[str, float | int | str]] = []

    for run_index in range(runs):
        seed = base_seed + run_index
        print("\n" + "=" * 64)
        print(f" VALIDITY-ORIENTED RUN {run_index + 1}/{runs} | SEED: {seed}")
        print("=" * 64)

        x_train, y_train, x_val, y_val, x_test, y_test = split_70_15_15(
            x,
            y,
            seed,
        )

        _, top_indices, attention = select_top25_on_train(
            x_train,
            y_train,
            feature_columns,
            seed,
            rf_estimators,
        )

        x_train_25 = x_train[:, top_indices]
        x_val_25 = x_val[:, top_indices]
        x_test_25 = x_test[:, top_indices]

        x_train_scaled, x_val_scaled, x_test_scaled = scale_on_train(
            x_train_25,
            x_val_25,
            x_test_25,
        )

        metrics = train_and_evaluate(
            x_train=to_5x5(x_train_scaled),
            y_train=y_train,
            x_val=to_5x5(x_val_scaled),
            y_val=y_val,
            x_test=to_5x5(x_test_scaled),
            y_test=y_test,
            attention=attention,
            seed=seed,
            epochs=epochs,
            batch_size=batch_size,
            learning_rate=learning_rate,
            dropout=dropout,
            verbose_epochs=verbose_epochs,
        )

        row: dict[str, float | int | str] = {
            "protocol": "validity_oriented",
            "run": run_index + 1,
            "seed": seed,
            **total_counts,
            **class_counts(y_train, "train"),
            **class_counts(y_val, "val"),
            **class_counts(y_test, "test"),
            **metrics,
        }
        all_results.append(row)

        print(
            f"[RUN {run_index + 1} RESULT] "
            f"AUC: {metrics['auc']:.4f} | F1: {metrics['f1']:.4f}"
        )

    results = pd.DataFrame(all_results)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    results.to_csv(output, index=False)

    print(f"\n[INFO] Results saved to: {output}")
    print(
        f"[SUMMARY] F1: {results['f1'].mean():.4f} "
        f"± {results['f1'].std(ddof=1):.4f}"
    )

    return results


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""

    parser = argparse.ArgumentParser(
        description="Run the validity-oriented protocol for the DoHBrw Task-2 case study."
    )
    parser.add_argument("--data-dir", default="data", help="Directory containing the two CSV files.")
    parser.add_argument(
        "--output",
        default="results/validity_oriented_protocol_mccv.csv",
        help="Output CSV path.",
    )
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--base-seed", type=int, default=42)
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--learning-rate", type=float, default=1e-3)
    parser.add_argument("--dropout", type=float, default=0.3)
    parser.add_argument("--rf-estimators", type=int, default=200)
    parser.add_argument(
        "--verbose-epochs",
        action="store_true",
        help="Print one line for every training epoch.",
    )
    return parser.parse_args()


def main() -> None:
    """Command-line entry point."""

    args = parse_args()
    run_experiment(
        data_dir=args.data_dir,
        output=args.output,
        runs=args.runs,
        base_seed=args.base_seed,
        epochs=args.epochs,
        batch_size=args.batch_size,
        learning_rate=args.learning_rate,
        dropout=args.dropout,
        rf_estimators=args.rf_estimators,
        verbose_epochs=args.verbose_epochs,
    )


if __name__ == "__main__":
    main()
