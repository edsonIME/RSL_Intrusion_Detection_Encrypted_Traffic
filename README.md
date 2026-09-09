# DoHBrw Evaluation-Protocol Case Study

Code, documentation, and result files for the validity-oriented case study reported in Section 7.2 of:

> **Intrusion Detection in Encrypted Network Traffic: A Systematic Review and Validity-Oriented Analysis of Learning-Based Approaches**  
> *International Journal of Information Security* — revise-and-resubmit version.

## Overview

This repository contains a **Task-2-specific reimplementation** based on the methodological description of MTL-DoHTA by Jung et al. and compares two composite evaluation protocols on CIRA-CIC-DoHBrw-2020:

1. **Baseline protocol** — stratified 80/20 train/test split, Random-Forest feature selection and Min-Max scaling fitted before the split, and best-epoch selection based on test-set F1.
2. **Validity-oriented protocol** — stratified 70/15/15 train/validation/test split, feature selection and scaling fitted using training data only, best-epoch selection using validation-set F1, and final evaluation on the held-out test partition.

The empirical component is an **illustrative case study of sensitivity to evaluation-protocol design**. It is not a full reproduction of the complete multi-task MTL-DoHTA framework, not a causal ablation study, and does not attribute the observed performance difference to any single methodological intervention.

Both protocols were evaluated using 30 Monte Carlo repetitions with matched seeds 42–71.

## Main case-study result

| Evaluation setting | Runs | F1-score (mean ± sample SD) |
| --- | ---: | ---: |
| Jung et al., Task 2 (reported) | — | 0.9988 |
| Baseline task-specific reimplementation | 30 | 0.9990 ± 0.0002 |
| Validity-oriented protocol | 30 | 0.6496 ± 0.0021 |

The difference between the two composite protocols is interpreted **descriptively rather than causally**, because several methodological components differ jointly.

## Repository structure

```text
dohbrw-protocol-case-study/
├── README.md
├── LICENSE
├── CITATION.cff
├── requirements.txt
├── .gitignore
│
├── data/
│   └── README.md
│
├── notebooks/
│   ├── 01_baseline_protocol.ipynb
│   └── 02_validity_oriented_protocol.ipynb
│
├── src/
│   ├── common.py
│   ├── baseline_protocol.py
│   ├── validity_oriented_protocol.py
│   └── summarize_results.py
│
├── results/
│   ├── README.md
│   ├── baseline_protocol_mccv.csv
│   └── validity_oriented_protocol_mccv.csv
│
└── docs/
    └── protocol_definition.md
```

The scripts under `src/` are the canonical executable implementation. The notebooks are lightweight interactive companions that call the same Python functions.

## Data

The dataset is **not redistributed** in this repository.

Prepare the Task-2 Layer-2 CSV files as:

```text
data/
├── l2-benign.csv
└── l2-malicious.csv
```

The exact case-study input counts and schema expectations are documented in [`data/README.md`](data/README.md).

Dataset reference:

> MontazeriShatoori, M., Davidson, L., Kaur, G., & Lashkari, A. H. (2020). *Detection of DoH tunnels using time-series classification of encrypted traffic.* IEEE DASC/PiCom/CBDCom/CyberSciTech 2020, pp. 63–70.

## Environment

Versions recorded for the reported runs:

- Ubuntu 24.04.4 LTS
- Python 3.10.16
- PyTorch 2.7.1
- scikit-learn 1.6.1
- NumPy 2.1.3
- pandas 2.3.1
- NVIDIA A2 GPU
- CUDA 12.6

Create a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

For the CUDA 12.6 PyTorch build used in the reported runs:

```bash
pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cu126
```

CPU execution is possible, although training will be substantially slower.

## Running the case study

### Baseline protocol

```bash
python src/baseline_protocol.py \
  --data-dir data \
  --output results/baseline_protocol_mccv_new.csv \
  --runs 30 \
  --base-seed 42
```

### Validity-oriented protocol

```bash
python src/validity_oriented_protocol.py \
  --data-dir data \
  --output results/validity_oriented_protocol_mccv_new.csv \
  --runs 30 \
  --base-seed 42
```

The defaults reproduce the case-study training configuration: 50 epochs, batch size 32, learning rate 0.001, dropout 0.3, and 200 Random-Forest estimators.

Use `--verbose-epochs` if epoch-level logs are desired.

## Summarizing results

To recompute mean and sample standard deviation from the curated historical results:

```bash
python src/summarize_results.py \
  results/baseline_protocol_mccv.csv \
  results/validity_oriented_protocol_mccv.csv
```

The script also reports the matched-seed F1 difference. If applied to new outputs from the refactored scripts, it additionally summarizes the saved confusion-matrix counts.

## Interactive notebooks

Start Jupyter:

```bash
jupyter lab
```

Then open:

- `notebooks/01_baseline_protocol.ipynb`
- `notebooks/02_validity_oriented_protocol.ipynb`

The notebooks import and execute the same functions exposed by the canonical scripts under `src/`.

## Protocol summary

| Component | Baseline protocol | Validity-oriented protocol |
| --- | --- | --- |
| Task | Task 2: benign vs. malicious DoH | Task 2: benign vs. malicious DoH |
| Partition | Stratified 80/20 train/test | Stratified 70/15/15 train/validation/test |
| Feature selection | Random Forest fitted before splitting | Random Forest fitted on training data only |
| Min-Max scaling | Fitted before splitting | Fitted on training data only |
| Model selection | Best epoch selected by test-set F1 | Best epoch selected by validation-set F1 |
| Test-set use | Epoch selection and final evaluation | Final evaluation only |
| Resampling | None | None |
| Decision rule | Two-logit `argmax`; no threshold tuning | Two-logit `argmax`; no threshold tuning |
| Repetitions | 30; seeds 42–71 | 30; seeds 42–71 |

See [`docs/protocol_definition.md`](docs/protocol_definition.md) for the complete step-by-step definition.

## Reproducibility notes

- The two protocols use matched Monte Carlo seeds 42–71.
- No class resampling or class rebalancing is applied.
- No post-hoc decision-threshold optimization is performed.
- The malicious class is treated as the positive class.
- Strong identifiers are excluded in both protocols and are not an experimental intervention.
- Numerical sanitization is deterministic and common to both protocols.
- The implementation addresses Task 2 only and must not be described as a full reproduction of MTL-DoHTA.
- Timing measurements depend on hardware and are not expected to reproduce exactly on different systems.
- New runs save partition sizes and per-run TN/FP/FN/TP counts for peer-review transparency.

## Historical result files

The curated files under `results/` contain the 30 runs used for the manuscript-level summaries:

```text
results/baseline_protocol_mccv.csv
results/validity_oriented_protocol_mccv.csv
```

See [`results/README.md`](results/README.md) for provenance and column definitions.

## Citation

If you use this repository or its result files, please cite the accompanying article:

```bibtex
@article{souza_encrypted_traffic_slr_2026,
  author  = {Edson Barbosa de Souza, Ronaldo Moreira Salles, Paulo César Pellanda },
  title   = {Intrusion Detection in Encrypted Network Traffic: A Systematic Review and Validity-Oriented Analysis of Learning-Based Approaches},
  journal = {International Journal of Information Security},
  year    = {2026},
  note    = {Revise-and-resubmit manuscript; replace with final bibliographic information after publication}
}
```

A `CITATION.cff` file is included for GitHub's citation interface. 

## License

The source code is distributed under the MIT License.

The CIRA-CIC-DoHBrw-2020 dataset is not covered by this repository's software license. Consult the dataset provider for the applicable terms.

## Scientific scope

This repository supports the **validity-oriented case study** presented in Section 7.2 of the accompanying systematic review.

The numerical difference between the two composite protocols should **not** be interpreted as the isolated causal effect of feature-selection placement, scaling placement, validation design, partition ratio, or any other individual methodological component. Such an attribution would require a dedicated ablation design.
