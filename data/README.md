# Data

The CIRA-CIC-DoHBrw-2020 dataset is **not redistributed** in this repository.

The case study uses the Layer-2 Task-2 CSV files:

```text
data/
├── l2-benign.csv
└── l2-malicious.csv
```

The case-study input files used for the results reported in Section 7.2 contained:

- 19,807 benign DoH flows;
- 249,836 malicious DoH flows;
- 269,643 flows in total.

These are the counts recorded by the instrumented campaign for every run (`total_benign`, `total_malicious` in `results/instrumented/*/runs.csv`). The benign count equals that of Table 3 of Jung et al. (19,807 benign-DoH flows); the malicious count exceeds the sum of the three tunnelling tools reported there (249,750) by 86 flows. Because the source code and exact preprocessing/data-export pipeline used by that study are not publicly available, the repository does not attempt to infer or silently reconcile the discrepancy.

The counts stated in the first revision of this file (19,805 / 249,840 / 269,645) did not match the input files and were corrected in the second-round revision.

Both protocols apply the same deterministic sanitisation to the candidate feature matrix: non-finite values are replaced by zero and values are clipped to ±1e9; no rows are removed.

## Expected schema

The scripts exclude the following metadata columns, when present:

- `SourceIP`
- `DestinationIP`
- `SourcePort`
- `DestinationPort`
- `TimeStamp`
- `Label`

After those columns and the locally created binary `target` are excluded, the scripts expect **29 numeric candidate traffic features**. They stop with a clear error if the feature count differs from 29.

Strong identifiers are excluded in **both** case-study protocols and are therefore not an experimental intervention in this repository.

## Obtaining the dataset

Obtain CIRA-CIC-DoHBrw-2020 from the dataset provider and prepare the two Layer-2 Task-2 CSV files with the names shown above.

Dataset reference:

> MontazeriShatoori, M., Davidson, L., Kaur, G., & Lashkari, A. H. (2020). *Detection of DoH tunnels using time-series classification of encrypted traffic.* IEEE DASC/PiCom/CBDCom/CyberSciTech 2020, pp. 63–70.

The dataset is governed by the terms established by its provider and is not covered by this repository's MIT software license.
