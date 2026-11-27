# Results

* `instrumented/baseline/` and `instrumented/validity/` — the campaign reported
  in the manuscript (seeds 42–71, 50 epochs): `runs.csv` (one row per seed),
  `epochs.csv` (one row per seed and epoch), `run_config.json`,
  `per_sample/seed_<s>.npz` (y_true, y_score, y_pred, test row indices),
  `checkpoints/seed_<s>.pt` (selected state, attention vector, selected
  features, Min–Max parameters). Produced by `src/run_protocol_instrumented.py`;
  see `docs/INSTRUMENTED_RERUN.md` for the column definitions.
* `instrumented/summary/` — tables, figure and consistency report produced by
  `src/aggregate_results.py`.
* `archived_superseded/` — the first-revision result files, kept for
  provenance only; see `ERRATUM.md` there.

## Reported results (manuscript Tables 15–16; mean ± sample SD, n = 30, seeds 42–71)

| Protocol | F1-score | ROC AUC | Recall | Precision | FPR | Selected epoch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 0.9990 ± 0.0002 | 0.9996 ± 0.0002 | 0.9991 ± 0.0003 | 0.9990 ± 0.0003 | 0.0130 ± 0.0037 | 44.1 ± 4.4 |
| Validity-oriented | 0.9990 ± 0.0003 | 0.9997 ± 0.0002 | 0.9991 ± 0.0004 | 0.9989 ± 0.0004 | 0.0133 ± 0.0044 | 45.6 ± 4.2 |

Paired difference baseline − validity-oriented: ΔF1 = +0.00001 ± 0.00033 (95 % CI [−0.00011, +0.00014]; Wilcoxon p = 0.87).
Mean confusion matrix (TN / FP / FN / TP): baseline 3909.4 / 51.6 / 45.3 / 49922.7 on 53,929 test flows; validity-oriented 2931.4 / 39.6 / 33.9 / 37442.1 on 40,447 test flows.

Every number above, the paired tests, the realised effect of test-set epoch selection and the
learning-curve table are reproduced from the committed files by:

```bash
python src/aggregate_results.py --root results/instrumented
python analysis/full_analysis.py results/instrumented results/archived_superseded
python analysis/feature_stability.py results/instrumented
python analysis/make_figure.py results/instrumented figures
```
