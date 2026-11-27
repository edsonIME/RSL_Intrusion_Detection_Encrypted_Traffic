"""Generate a *synthetic* stand-in for the two DoHlyzer Layer-2 CSV files.

This is NOT the CIRA-CIC-DoHBrw-2020 data and must never be used for reported
results. Its only purpose is a one-minute smoke test of
``run_protocol_instrumented.py`` and ``aggregate_results.py`` on a CPU before a
long GPU campaign: same column names, same identifier columns, 29 numeric
features (``common.EXPECTED_NUMERIC_FEATURES``), and a class imbalance similar
to the real benign/malicious ratio.

Usage::

    python src/make_synthetic_smoke_data.py --out-dir data_smoke --n-benign 600 --n-malicious 4400
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

IDENTIFIERS = ["SourceIP", "DestinationIP", "SourcePort", "DestinationPort", "TimeStamp"]
STAT_SUFFIXES = ["Variance", "StandardDeviation", "Mean", "Median", "Mode",
                 "SkewFromMedian", "SkewFromMode", "CoefficientofVariation"]
NUMERIC = (
    ["Duration", "FlowBytesSent", "FlowSentRate", "FlowBytesReceived", "FlowReceivedRate"]
    + [f"PacketLength{s}" for s in STAT_SUFFIXES]
    + [f"PacketTime{s}" for s in STAT_SUFFIXES]
    + [f"ResponseTimeTime{s}" for s in STAT_SUFFIXES]
)
assert len(NUMERIC) == 29


def make_frame(n: int, label: str, shift: float, rng: np.random.Generator) -> pd.DataFrame:
    """Draw ``n`` synthetic flows; ``shift`` moves a few features so classes are separable."""

    data = {name: rng.lognormal(mean=1.0, sigma=1.0, size=n) for name in NUMERIC}
    for name in ("Duration", "FlowBytesSent", "PacketLengthMean", "PacketTimeMean"):
        data[name] = data[name] * (1.0 + shift) + rng.normal(0, 0.1, size=n)
    frame = pd.DataFrame(data)
    frame.insert(0, "TimeStamp", pd.date_range("2020-01-01", periods=n, freq="s").astype(str))
    frame.insert(0, "DestinationPort", 443)
    frame.insert(0, "SourcePort", rng.integers(1024, 65535, size=n))
    frame.insert(0, "DestinationIP", "1.1.1.1")
    frame.insert(0, "SourceIP", [f"192.168.0.{i % 250 + 1}" for i in range(n)])
    frame["Label"] = label
    return frame


def main() -> None:
    """Command-line entry point."""

    parser = argparse.ArgumentParser(description="Synthetic smoke-test data with the DoHlyzer L2 schema.")
    parser.add_argument("--out-dir", default="data_smoke")
    parser.add_argument("--n-benign", type=int, default=600)
    parser.add_argument("--n-malicious", type=int, default=4400)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    make_frame(args.n_benign, "Benign", shift=0.0, rng=rng).to_csv(out / "l2-benign.csv", index=False)
    make_frame(args.n_malicious, "Malicious", shift=1.5, rng=rng).to_csv(out / "l2-malicious.csv", index=False)
    print(f"[INFO] Synthetic files written to {out} (benign={args.n_benign}, malicious={args.n_malicious}) — NOT real data.")


if __name__ == "__main__":
    main()
