# analysis/

Scripts that derive the numbers and the figure of Section 7.2 from the committed result
files (no re-training needed). Run them from the repository root:

| Script | Input | Output |
| --- | --- | --- |
| `full_analysis.py` | `results/instrumented`, `results/archived_superseded` | partitions (Table 14); independent recomputation of every per-run metric from the per-sample outputs; full-precision summary (Tables 15–16); paired comparison (t/bootstrap CIs, Wilcoxon, paired t, TOST); realised effect of test-set epoch selection; learning-curve rows (Table 17); per-seed comparison with the withdrawn first-revision CSVs. Writes `results/instrumented/summary/epoch_selection_validity.csv`. |
| `feature_stability.py` | `results/instrumented` (checkpoints) | agreement of the selected top-25 features between protocols (Jaccard, identical sets), features selected in all seeds, Min-Max parameters on the common features per (feature, seed) pair: share of pairs whose minimum/maximum coincide and distribution of the relative range difference (median, mean, 95th percentile, maximum). |
| `make_figure.py` | `results/instrumented` | `figures/fig_epoch_curves.pdf` / `.png` (training loss and F1 per epoch, mean ± SD over seeds). |

```bash
python analysis/full_analysis.py results/instrumented results/archived_superseded
python analysis/feature_stability.py results/instrumented
python analysis/make_figure.py results/instrumented figures
```

Dependencies beyond `requirements.txt`: `scipy` and `matplotlib`.
