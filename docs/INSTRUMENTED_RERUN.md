# Instrumented re-execution of the Section 7.2 protocols

## Purpose

The first-revision result files (`results/archived_superseded/*_mccv.csv`) keep one summary row per Monte
Carlo repetition. The second review round asked for the confusion matrix and the
ROC AUC of every run, and for the training loss and the validation F1 of every
epoch, and noted that the archived threshold metrics of the validity-oriented
protocol (recall ≈ 0.50, FPR ≈ 0.50, precision equal to the positive-class
prevalence) are incompatible with the archived AUC (0.9994–0.9996): a ROC curve
through the operating point (FPR, TPR) = (0.5, 0.5) cannot have an area above
0.75. The released code derives the predicted class (`argmax` of the logits) and
the score (softmax probability of the malicious class) from the *same* logits, so
that combination cannot be produced by it.

`src/run_protocol_instrumented.py` re-runs both protocols **unchanged** — every
experimental step is imported from `src/baseline_protocol.py`,
`src/validity_oriented_protocol.py` and `src/common.py` — and only adds observation.

## What is recorded

| File | Granularity | Content |
| --- | --- | --- |
| `epochs.csv` | one row per (seed, epoch) | `train_loss`, `train_f1_online`, `selection_set` (`val` or `test`), `sel_loss`, `sel_f1`, `sel_auc`, `sel_tn/fp/fn/tp`, `is_best_so_far`, `epoch_time_s`; optionally `test_*_epoch` (diagnosis only) |
| `runs.csv` | one row per seed | partition sizes; `selected_epoch`, `best_selection_f1`; test `tn/fp/fn/tp`, `precision`, `recall`, `f1`, `accuracy`, `auc`; `fpr`, `n_pred_threshold_mismatch`, `auc_lower_bound`, `auc_upper_bound`, `auc_within_bounds`; `f1_all_malicious`, `f1_random_half`, `accuracy_majority`; timing |
| `per_sample/seed_<s>.npz` | per sample | `y_true`, `y_score`, `y_pred`, `test_indices` (rows of the concatenated benign+malicious frame), `selected_epoch` |
| `checkpoints/seed_<s>.pt` | per run | selected `state_dict`, attention vector, selected feature indices/names, Min-Max `data_min_`/`data_max_` |
| `run_config.json` | per campaign | hyper-parameters, library versions, device, git commit, command line |

### Self-consistency diagnostics (per run)

* `n_pred_threshold_mismatch` — number of test samples where `argmax(logits)` differs
  from `score > 0.5`; must be 0 (exact ties at 0.5 aside).
* `auc_lower_bound = TPR·(1−FPR)` and `auc_upper_bound = 1 − FPR·(1−TPR)` — any ROC
  curve through the observed operating point has an area inside this interval;
  `auc_within_bounds` must be `True`. For (0.5, 0.5) the upper bound is 0.75.
* `f1_all_malicious` and `f1_random_half` — label-independent references
  (the archived validity-oriented F1 coincided with the second one).

## Running

```bash
# one-minute smoke test on synthetic data (CPU)
python src/make_synthetic_smoke_data.py --out-dir data_smoke
python src/run_protocol_instrumented.py --protocol validity --data-dir data_smoke --seeds 42-43 --epochs 2 --rf-estimators 20 --out-dir results/smoke/validity
python src/aggregate_results.py --root results/smoke

# full campaign (restartable; completed seeds are skipped)
python src/run_protocol_instrumented.py --protocol validity --data-dir data --seeds 42-71 --out-dir results/instrumented/validity --log-test-per-epoch
python src/run_protocol_instrumented.py --protocol baseline --data-dir data --seeds 42-71 --out-dir results/instrumented/baseline
python src/aggregate_results.py --root results/instrumented
```

`notebooks/03_instrumented_rerun.ipynb` wraps the same commands for Colab.

## Outputs of `aggregate_results.py` (`results/instrumented/summary/`)

* `summary_table.tex` / `.csv` — mean ± sample SD per protocol (AUC, precision, recall,
  F1, accuracy, TN/FP/FN/TP, selected epoch) and the trivial references;
* `per_run_baseline.tex`, `per_run_validity.tex`, `per_run_paired.tex` — one row per seed;
* `paired_comparison.csv` — paired differences (baseline − validity) with 95 % t-interval
  and Wilcoxon signed-rank p-value;
* `epoch_curves.pdf` / `.png` — training loss and selection-set F1 per epoch, mean ± SD;
* `consistency_report.txt` — the diagnostics above for every run;
* `numbers_for_letter.md` — key figures formatted for the response letter.

## Notes on reproducibility

Seeding follows `common.set_seed` exactly as in the released scripts (Python, NumPy,
PyTorch, cuDNN deterministic mode). Bit-wise identical results across different GPUs
or library versions are not guaranteed; `run_config.json` records the environment of
each campaign, and the per-sample outputs make every reported number recomputable.
