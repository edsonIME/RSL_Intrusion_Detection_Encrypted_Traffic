# Results

This directory contains the 30-run Monte Carlo results used to support the validity-oriented case study in Section 7.2.

## Curated result files

- `baseline_protocol_mccv.csv`
- `validity_oriented_protocol_mccv.csv`

Each file contains **30 genuine run rows only**. Historical aggregate `MEAN`/`SD` rows from the development notebook were removed from the curated validity-oriented CSV so that both files use the same tidy format.

The numerical values themselves were preserved from the result files supplied with the case-study archive; only public-facing names and row organization were standardized.

## Reported F1 results

| Protocol | Runs | F1-score (mean ± sample SD) |
| --- | ---: | ---: |
| Baseline | 30 | 0.9990 ± 0.0002 |
| Validity-oriented | 30 | 0.6496 ± 0.0021 |

The matched seeds are 42–71.

## Columns in the curated historical CSVs

The archived CSVs contain the columns produced by the final notebooks:

- `protocol`: public-facing protocol name added during repository curation;
- `run`: Monte Carlo repetition number;
- `seed`: random seed;
- `auc`: ROC AUC;
- `recall`: positive-class recall;
- `precision`: positive-class precision;
- `f1`: positive-class F1-score;
- `accuracy`: accuracy;
- `train_time_total`: total training time for the run;
- `test_time_total`: total test inference time;
- `train_time_epoch_mean`: mean epoch duration;
- `train_time_epoch_std_in_run`: within-run SD of epoch durations;
- `test_time_batch_mean`: mean test-batch inference time;
- `test_time_batch_std_in_run`: within-run SD of test-batch inference times.

## New executions

The refactored scripts under `src/` additionally save, for every run:

- exact dataset and partition counts;
- `tn`, `fp`, `fn`, and `tp` confusion-matrix counts.

This additional logging does **not** change the experimental protocol. It is included so that the split-distribution and confusion-matrix reporting requested during peer review can be reproduced directly from future executions.

## Recomputing the summaries

Run:

```bash
python src/summarize_results.py \
  results/baseline_protocol_mccv.csv \
  results/validity_oriented_protocol_mccv.csv
```

The script ignores non-run aggregate rows if it is applied to older development CSVs and computes sample standard deviations using `ddof=1`.
