# DoHBrw Evaluation-Protocol Case Study

Code, documentation, supplementary material and result files for the validity-oriented case study reported in Section 7.2 of:

> **Intrusion Detection in Encrypted Network Traffic: A Systematic Review and Validity-Oriented Analysis of Learning-Based Approaches**  
> *International Journal of Information Security* — second-round revise-and-resubmit version.

## Overview

This repository contains a **Task-2-specific reimplementation** based on the methodological description of MTL-DoHTA by Jung et al. and compares two composite evaluation protocols on CIRA-CIC-DoHBrw-2020:

1. **Baseline protocol** — stratified 80/20 train/test split, Random-Forest feature selection and Min-Max scaling fitted before the split, and best-epoch selection based on test-set F1.
2. **Validity-oriented protocol** — stratified 70/15/15 train/validation/test split, feature selection and scaling fitted using training data only, best-epoch selection using validation-set F1, and final evaluation on the held-out test partition.

Both protocols were executed by the same **instrumented implementation** (`src/run_protocol_instrumented.py`), which imports every experimental step unchanged from the released scripts (`src/common.py`, `src/baseline_protocol.py`, `src/validity_oriented_protocol.py`) and records, for every run, the per-epoch training loss and selection-set metrics, the final confusion matrix and ROC AUC, the per-sample test outputs, the selected model state and the preprocessing parameters. Both protocols were evaluated with 30 Monte Carlo repetitions and matched seeds 42–71.

The empirical component is an **illustrative case study of sensitivity to evaluation-protocol design**. It is not a full reproduction of the complete multi-task MTL-DoHTA framework, not a causal ablation study, and does not attribute any result to a single methodological intervention.

## Main case-study result

Instrumented re-execution, seeds 42–71, 50 epochs (mean ± sample SD over 30 runs; the malicious class is the positive class):

| Evaluation setting | Runs | F1-score | ROC AUC | Recall | Precision | FPR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Jung et al., Task 2 (reported) | — | 0.9988 | — | — | — | — |
| Baseline protocol | 30 | 0.9990 ± 0.0002 | 0.9996 ± 0.0002 | 0.9991 ± 0.0003 | 0.9990 ± 0.0003 | 0.0130 ± 0.0037 |
| Validity-oriented protocol | 30 | 0.9990 ± 0.0003 | 0.9997 ± 0.0002 | 0.9991 ± 0.0004 | 0.9989 ± 0.0004 | 0.0133 ± 0.0044 |

Paired difference baseline − validity-oriented (matched seeds, n = 30): ΔF1 = +0.00001 ± 0.00033, 95 % CI [−0.00011, +0.00014], Wilcoxon p = 0.87; equivalence within ±0.001 (TOST) p = 2.1 × 10⁻¹⁶. Label-independent references on the same test partitions: F1 = 0.9619 for predicting every flow malicious and 0.6495 for a label-independent Bernoulli(0.5) classifier.

The two protocols therefore yield the same performance within Monte Carlo variability on this dataset. The realised optimistic effect of selecting the epoch on the test set (baseline protocol) is quantified on the same runs: the maximum test F1 over the 50 epochs exceeds the test F1 at the validation-selected epoch by 0.00005 on average (SD 0.00007, max 0.00023).

> **Erratum.** The validity-oriented result file distributed with the first revision (F1 = 0.6496 ± 0.0021) was **not reproducible by the released code** and has been withdrawn; it is kept under `results/archived_superseded/` for provenance only. See [`results/archived_superseded/ERRATUM.md`](results/archived_superseded/ERRATUM.md).

## Repository structure

```text
.
├── README.md
├── LICENSE
├── CITATION.cff
├── requirements.txt
├── .gitignore
│
├── data/
│   └── README.md                      # how to prepare the two Layer-2 Task-2 CSV files (not redistributed)
│
├── src/
│   ├── common.py                      # shared steps (loading, sanitisation, model, training loop)
│   ├── baseline_protocol.py           # baseline protocol (released implementation)
│   ├── validity_oriented_protocol.py  # validity-oriented protocol (released implementation)
│   ├── run_protocol_instrumented.py   # instrumented runner used for the reported campaign
│   ├── aggregate_results.py           # summary tables, paired comparison, epoch curves
│   ├── make_synthetic_smoke_data.py   # one-minute synthetic smoke test
│   └── summarize_results.py           # summaries of the archived first-revision CSVs only
│
├── analysis/
│   ├── full_analysis.py               # every number of Section 7.2 (Tables 14-17 and text)
│   ├── feature_stability.py           # selected features and Min-Max ranges across protocols/seeds
│   └── make_figure.py                 # manuscript figure (training loss and F1 per epoch)
│
├── notebooks/
│   ├── 01_baseline_protocol.ipynb
│   ├── 02_validity_oriented_protocol.ipynb
│   └── 03_instrumented_rerun.ipynb
│
├── results/
│   ├── README.md
│   ├── instrumented/
│   │   ├── baseline/                  # runs.csv, epochs.csv, run_config.json, per_sample/, checkpoints/
│   │   ├── validity/                  # same, plus held-out test F1 per epoch (diagnosis only)
│   │   └── summary/                   # outputs of src/aggregate_results.py
│   └── archived_superseded/           # first-revision CSVs (withdrawn) and ERRATUM.md
│
├── supplementary/
│   ├── Supplementary_Material_S1_Corpus_Coding.xlsx
│   ├── Supplementary_Material_S2_PRISMA_2020_Checklist.xlsx
│   ├── Supplementary_Material_S3_Case_Study_Records.zip
│   ├── S1_change_log.csv              # cell-by-cell changes of S1 in the second-round revision
│   ├── S1_change_log_v2.0.1.csv       # post-review adjustments of S1 (per-dataset D4 columns, ref_no)
│   └── s1_round2_tools/               # scripts that applied and verified those changes
│
└── docs/
    └── INSTRUMENTED_RERUN.md          # column definitions and self-consistency checks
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

The files used for the reported campaign contained 269,643 flows (19,807 benign; 249,836 malicious); see [`data/README.md`](data/README.md) for the counts, the SHA-256 of the two input files, the schema expectations and the deterministic sanitisation applied by both protocols.

Dataset reference:

> MontazeriShatoori, M., Davidson, L., Kaur, G., & Lashkari, A. H. (2020). *Detection of DoH tunnels using time-series classification of encrypted traffic.* IEEE DASC/PiCom/CBDCom/CyberSciTech 2020, pp. 63–70.

## Environment

Versions recorded for the reported runs (`results/instrumented/*/run_config.json`):

- Ubuntu 24.04.4 LTS
- Python 3.10.16
- PyTorch 2.7.1 (CUDA 12.6)
- scikit-learn 1.6.1
- NumPy 2.1.3
- pandas 2.3.1
- NVIDIA A2 GPU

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

CPU execution is possible, although training will be substantially slower (17–20 min per run on the A2 GPU).

## Running the case study

### Reported campaign (instrumented runner; restartable, completed seeds are skipped)

```bash
python src/run_protocol_instrumented.py --protocol baseline --data-dir data --seeds 42-71 --out-dir results/instrumented/baseline
python src/run_protocol_instrumented.py --protocol validity --data-dir data --seeds 42-71 --out-dir results/instrumented/validity --log-test-per-epoch
python src/aggregate_results.py --root results/instrumented
```

`--log-test-per-epoch` records, for the validity-oriented protocol only, the F1 on the held-out test partition at every epoch; it is used for diagnosis (the realised effect of test-set selection) and never for model selection. The defaults reproduce the case-study training configuration: 50 epochs, batch size 32, learning rate 0.001, dropout 0.3, and 200 Random-Forest estimators.

A one-minute smoke test on synthetic data (CPU):

```bash
python src/make_synthetic_smoke_data.py --out-dir data_smoke
python src/run_protocol_instrumented.py --protocol validity --data-dir data_smoke --seeds 42-43 --epochs 2 --rf-estimators 20 --out-dir results/smoke/validity
python src/aggregate_results.py --root results/smoke
```

See [`docs/INSTRUMENTED_RERUN.md`](docs/INSTRUMENTED_RERUN.md) for the definition of every recorded column and of the two self-consistency checks evaluated on every run.

### Released protocol scripts (summary CSV only)

```bash
python src/baseline_protocol.py --data-dir data --output results/baseline_protocol_mccv_new.csv --runs 30 --base-seed 42
python src/validity_oriented_protocol.py --data-dir data --output results/validity_oriented_protocol_mccv_new.csv --runs 30 --base-seed 42
```

These scripts implement the same protocols and are what the instrumented runner imports; they keep one summary row per run.

## Reproducing the numbers and the figure of Section 7.2

From the committed result files, without re-training:

```bash
python analysis/full_analysis.py results/instrumented results/archived_superseded   # Tables 14-17, paired tests, realised selection effect, erratum check
python analysis/feature_stability.py results/instrumented                            # selected features and Min-Max ranges across protocols and seeds
python analysis/make_figure.py results/instrumented figures                          # fig_epoch_curves.pdf / .png
```

`full_analysis.py` also recomputes every per-run metric from the per-sample outputs and checks that it equals the logged value.

## Interactive notebooks

Start Jupyter (`jupyter lab`) and open:

- `notebooks/01_baseline_protocol.ipynb`
- `notebooks/02_validity_oriented_protocol.ipynb`
- `notebooks/03_instrumented_rerun.ipynb` (the reported campaign; also runs on Colab)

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
| Logging | Per-epoch loss/F1/AUC on the selection partition; per-run confusion matrix, AUC, per-sample outputs, checkpoint | Same, plus held-out test F1 per epoch (diagnosis only) |

## Reproducibility notes

- The two protocols use matched Monte Carlo seeds 42–71; the partition sizes are identical across seeds by stratification.
- No class resampling or class rebalancing is applied; no post-hoc decision-threshold optimisation is performed.
- The malicious class is treated as the positive class.
- Strong identifiers (`SourceIP`, `DestinationIP`, `SourcePort`, `DestinationPort`, `TimeStamp`) are excluded in both protocols and are not an experimental intervention.
- Numerical sanitisation is deterministic and common to both protocols (non-finite values replaced by zero, values clipped to ±10⁹; no rows removed).
- Two self-consistency checks are evaluated on every run: the predicted class equals the indicator of a malicious-class probability above 0.5 for every test flow, and the ROC AUC lies inside the interval [TPR·(1−FPR), 1 − FPR·(1−TPR)] implied by the observed operating point. Both passed in all 60 runs.
- The implementation addresses Task 2 only and must not be described as a full reproduction of MTL-DoHTA.
- Timing measurements depend on hardware and are not expected to reproduce exactly on different systems.

## Result files

- `results/instrumented/` — the campaign reported in the manuscript (per-run records, per-epoch records, per-sample outputs, checkpoints, summary); see [`results/README.md`](results/README.md).
- `results/archived_superseded/` — the first-revision CSVs, withdrawn; see the erratum there. `src/summarize_results.py` applies to these files only.
- `supplementary/Supplementary_Material_S3_Case_Study_Records.zip` — `runs.csv`, `epochs.csv` and `run_config.json` of both protocols, as submitted with the manuscript.

## Citation

If you use this repository or its result files, please cite the accompanying article:

```bibtex
@article{souza_encrypted_traffic_slr_2026,
  author  = {Edson Barbosa de Souza and Ronaldo Moreira Salles and Paulo César Pellanda},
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

The case study compares two composite protocols on one dataset and one feature representation. The absence of a performance difference between them says nothing about the sufficiency of that representation for DoH detection, and the quantified effect of test-set epoch selection is specific to this dataset, model and training length. Attributing any result to an individual methodological component would require a dedicated ablation design.
