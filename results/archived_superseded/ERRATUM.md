# Erratum — archived result files (superseded)

The two files in this folder are the per-repetition result files distributed
with the first revision of the manuscript (`baseline_protocol_mccv.csv`,
`validity_oriented_protocol_mccv.csv`). They are kept for provenance only and
must not be used.

* `baseline_protocol_mccv.csv` is reproduced exactly, seed by seed, by the
  released code (`src/baseline_protocol.py` via `src/run_protocol_instrumented.py`,
  seeds 42–71): F1, AUC, recall, precision and accuracy differ by 0.0 at the
  precision of the file for all 30 seeds.
* `validity_oriented_protocol_mccv.csv` is **not** reproducible by the released
  code in any column. Its threshold metrics (recall 0.50, FPR 0.50, precision
  equal to the class prevalence, F1 0.6496) are those of label-independent
  predictions, which is incompatible with its own AUC column (a ROC curve
  through the operating point (0.5, 0.5) cannot exceed 0.75); the released code
  derives the predicted class and the ROC score from the same logits and
  cannot produce such a file. Its AUC values also differ from the re-executed
  ones per seed (up to 4.8e-4). The file originated from an execution that is
  not the released code and could not be traced; all figures derived from it
  have been withdrawn.

The results reported in the manuscript are those under `results/instrumented/`
(`runs.csv`, `epochs.csv`, per-sample outputs and checkpoints for both
protocols), produced by `src/run_protocol_instrumented.py` on 2026-11-23
(Python 3.10.16, PyTorch 2.7.1+cu126, scikit-learn 1.6.1, NVIDIA A2).
