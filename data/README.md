# Data

The CIRA-CIC-DoHBrw-2020 dataset is **not redistributed** in this repository.

The case study uses the Layer-2 Task-2 CSV files:

```text
data/
├── l2-benign.csv
└── l2-malicious.csv
```

The case-study input files used for the results reported in Section 7.2 contained:

- 19,805 benign DoH flows;
- 249,840 malicious DoH flows;
- 269,645 flows in total.

These counts are the observed counts of the files used in the case study. The manuscript explicitly notes that they differ slightly from the counts reported in Table 3 of Jung et al. Because the source code and exact preprocessing/data-export pipeline used by that study are not publicly available, the repository does not attempt to infer or silently reconcile the discrepancy.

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
