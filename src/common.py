"""Shared utilities for the DoHBrw evaluation-protocol case study.

The functions in this module preserve the model architecture and preprocessing
operations used in the original case-study notebooks while making the code
portable and reusable from command-line scripts and notebooks.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from torch.utils.data import Dataset


IDENTIFIER_COLUMNS = [
    "SourceIP",
    "DestinationIP",
    "SourcePort",
    "DestinationPort",
    "TimeStamp",
    "Label",
]

EXPECTED_NUMERIC_FEATURES = 29


class FlowImageDataset(Dataset):
    """PyTorch dataset for 5x5 flow-feature images and binary labels."""

    def __init__(self, x_img: np.ndarray, y: np.ndarray) -> None:
        self.x = torch.tensor(x_img, dtype=torch.float32)
        self.y = torch.tensor(y, dtype=torch.long)

    def __len__(self) -> int:
        return len(self.x)

    def __getitem__(self, index: int):
        return self.x[index], self.y[index]


class StaticAttention(nn.Module):
    """Static feature-importance-guided attention used by the case study."""

    def __init__(self, attention_weights: np.ndarray) -> None:
        super().__init__()
        self.register_buffer(
            "attention",
            torch.tensor(attention_weights, dtype=torch.float32),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Expand the fixed Random-Forest importance vector to the batch shape.
        attention = self.attention.view(1, -1).expand_as(x)

        # Preserve the numerical clamp used in the final notebooks.
        z = torch.clamp(x * attention, -50.0, 50.0)
        scores = F.softmax(z, dim=1)
        return x * scores


class CNNStaticAttentionBinary(nn.Module):
    """Task-2 binary CNN with static feature-importance-guided attention."""

    def __init__(
        self,
        num_features: int = 25,
        dropout: float = 0.3,
        attention_weights: np.ndarray | None = None,
    ) -> None:
        super().__init__()

        self.conv1 = nn.Conv2d(1, 32, kernel_size=3, padding=1)
        self.pool = nn.MaxPool2d(kernel_size=2)
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, padding=1)
        self.conv3 = nn.Conv2d(64, 128, kernel_size=3, padding=1)
        self.gap = nn.AdaptiveAvgPool2d((1, 1))

        self.fc1 = nn.Linear(128, 64)
        self.fc2 = nn.Linear(64, num_features)
        self.dropout = nn.Dropout(dropout)

        if attention_weights is None:
            attention_weights = (
                np.ones(num_features, dtype=np.float32) / num_features
            )

        self.attention = StaticAttention(attention_weights)
        self.output = nn.Linear(num_features, 2)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = F.relu(self.conv1(x))
        x = self.pool(x)
        x = F.relu(self.conv2(x))
        x = F.relu(self.conv3(x))
        x = self.gap(x).view(x.size(0), -1)

        x = self.dropout(F.relu(self.fc1(x)))
        x = self.dropout(F.relu(self.fc2(x)))
        x = self.attention(x)
        return self.output(x)


def set_seed(seed: int) -> None:
    """Set Python, NumPy, and PyTorch seeds for reproducible repetitions."""

    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)

    # These settings match the deterministic configuration in the final notebooks.
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


def resolve_data_files(data_dir: str | Path) -> tuple[Path, Path]:
    """Resolve and validate the two Task-2 Layer-2 CSV input files."""

    data_dir = Path(data_dir).expanduser().resolve()
    benign_path = data_dir / "l2-benign.csv"
    malicious_path = data_dir / "l2-malicious.csv"

    missing = [path for path in (benign_path, malicious_path) if not path.exists()]
    if missing:
        missing_text = ", ".join(str(path) for path in missing)
        raise FileNotFoundError(
            "Missing required Task-2 CSV file(s): " + missing_text
        )

    return benign_path, malicious_path


def load_task2_data(data_dir: str | Path) -> pd.DataFrame:
    """Load benign and malicious DoH CSV files and create the binary target."""

    benign_path, malicious_path = resolve_data_files(data_dir)

    benign_df = pd.read_csv(benign_path)
    malicious_df = pd.read_csv(malicious_path)

    benign_df["target"] = 0
    malicious_df["target"] = 1

    return pd.concat([benign_df, malicious_df], ignore_index=True)


def infer_feature_columns(df: pd.DataFrame) -> list[str]:
    """Return numeric candidate features after excluding metadata identifiers."""

    columns_to_drop = [column for column in IDENTIFIER_COLUMNS if column in df.columns]
    candidate_df = df.drop(columns=columns_to_drop, errors="ignore")
    candidate_df = candidate_df.drop(columns=["target"], errors="ignore")

    feature_columns = [
        column
        for column in candidate_df.columns
        if pd.api.types.is_numeric_dtype(candidate_df[column])
    ]

    if len(feature_columns) != EXPECTED_NUMERIC_FEATURES:
        raise ValueError(
            "Unexpected numeric feature count. "
            f"Expected {EXPECTED_NUMERIC_FEATURES}, found {len(feature_columns)}. "
            "Check that the input files use the expected DoHlyzer Layer-2 schema."
        )

    return feature_columns


def sanitize_numeric(df: pd.DataFrame, columns: Iterable[str]) -> None:
    """Apply the deterministic numerical sanitization used in both protocols."""

    columns = list(columns)
    df[columns] = df[columns].replace([np.inf, -np.inf], np.nan)
    df[columns] = df[columns].fillna(0.0)
    df[columns] = df[columns].clip(-1e9, 1e9)


def to_5x5(x_25: np.ndarray) -> np.ndarray:
    """Reshape 25 selected features into the 1x5x5 model input."""

    return x_25.reshape(-1, 1, 5, 5).astype(np.float32)


def class_counts(y: np.ndarray, prefix: str) -> dict[str, int]:
    """Return total, benign, and malicious counts for one partition."""

    y = np.asarray(y)
    return {
        f"{prefix}_n": int(len(y)),
        f"{prefix}_benign": int(np.sum(y == 0)),
        f"{prefix}_malicious": int(np.sum(y == 1)),
    }


def binary_metrics(
    y_true: list[int] | np.ndarray,
    y_pred: list[int] | np.ndarray,
    y_score: list[float] | np.ndarray,
) -> dict[str, float | int]:
    """Compute the binary metrics and confusion counts saved for every run."""

    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    y_score = np.asarray(y_score)

    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()

    return {
        "auc": float(roc_auc_score(y_true, y_score)),
        "recall": float(recall_score(y_true, y_pred, average="binary")),
        "precision": float(
            precision_score(y_true, y_pred, average="binary", zero_division=0)
        ),
        "f1": float(f1_score(y_true, y_pred, average="binary")),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


def get_device() -> torch.device:
    """Return the CUDA device when available, otherwise CPU."""

    return torch.device("cuda" if torch.cuda.is_available() else "cpu")
