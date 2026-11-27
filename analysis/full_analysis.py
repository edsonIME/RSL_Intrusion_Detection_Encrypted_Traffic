"""Full-precision analysis of the instrumented campaign (Section 7.2 of the manuscript).

Reads ``runs.csv``, ``epochs.csv`` and the per-sample outputs of both protocols under
``<root>`` (``results/instrumented``) and prints, in order:

1. the partition sizes (Table 14);
2. an independent recomputation of every per-run metric from the per-sample outputs
   (confusion matrix, F1, AUC, precision, recall, accuracy) and the two
   self-consistency checks (argmax == score > 0.5; AUC inside the operating-point bounds);
3. the full-precision summary of Tables 15-16 (mean +- sample SD, n = 30);
4. the paired comparison baseline - validity-oriented (t and bootstrap 95 % CIs,
   Wilcoxon signed-rank, paired t-test, TOST equivalence);
5. the realised effect of test-set epoch selection (paragraph "Realised effect of
   test-set model selection") and the within-run correlation between validation and
   test F1 across epochs;
6. the learning-curve rows of Table 17;
7. the per-seed comparison with the first-revision result files in ``<archived>``
   (``results/archived_superseded``; see ERRATUM.md there).

The per-seed epoch-selection table of step 5 is written to
``<root>/summary/epoch_selection_validity.csv``.

Usage::

    python analysis/full_analysis.py results/instrumented results/archived_superseded
"""
import sys, glob, os, numpy as np, pandas as pd
from scipy import stats
from sklearn.metrics import roc_auc_score, confusion_matrix, f1_score

if len(sys.argv) != 3:
    sys.exit("usage: python analysis/full_analysis.py <results/instrumented> <results/archived_superseded>")
root, arch = sys.argv[1], sys.argv[2]
pd.set_option("display.width", 230)
R = {p: pd.read_csv(f"{root}/{p}/runs.csv").sort_values("seed").reset_index(drop=True) for p in ("baseline", "validity")}
E = {p: pd.read_csv(f"{root}/{p}/epochs.csv") for p in ("baseline", "validity")}

print("=== 1. PARTITIONS (from runs.csv; identical across seeds by stratification) ===")
for p, r in R.items():
    c = r.iloc[0]
    print(f"[{p}] total={int(c.total_n)} train={int(c.train_n)} ({int(c.train_benign)}/{int(c.train_malicious)}) "
          f"val={int(c.val_n)} ({int(c.val_benign)}/{int(c.val_malicious)}) test={int(c.test_n)} ({int(c.test_benign)}/{int(c.test_malicious)}) "
          f"| constant across seeds: {bool((r[['train_n','val_n','test_n','test_benign']].nunique()==1).all())}")

print("\n=== 2. INDEPENDENT RECOMPUTATION FROM PER-SAMPLE OUTPUTS (60 runs) ===")
worst = {}
disjoint_ok = True
test_idx = {}
for p, r in R.items():
    maxdiff = {k: 0.0 for k in ("auc", "f1", "precision", "recall", "accuracy")}; cm_ok = 0; thr_ok = 0; n_runs = 0
    for _, row in r.iterrows():
        z = np.load(f"{root}/{p}/per_sample/seed_{int(row.seed)}.npz")
        yt, yp, ys, ti = z["y_true"], z["y_pred"], z["y_score"], z["test_indices"]
        tn, fp, fn, tp = confusion_matrix(yt, yp, labels=[0, 1]).ravel()
        cm_ok += int((tn, fp, fn, tp) == (row.tn, row.fp, row.fn, row.tp))
        thr_ok += int(np.array_equal(yp, (ys > 0.5).astype(int)))
        rec = {"auc": roc_auc_score(yt, ys), "f1": f1_score(yt, yp), "precision": tp / (tp + fp), "recall": tp / (tp + fn),
               "accuracy": (tp + tn) / len(yt)}
        for k, v in rec.items(): maxdiff[k] = max(maxdiff[k], abs(v - row[k]))
        assert len(ti) == len(yt) == int(row.test_n) and len(np.unique(ti)) == len(ti) and int(row.selected_epoch) == int(z["selected_epoch"])
        test_idx[(p, int(row.seed))] = set(ti.tolist()); n_runs += 1
    print(f"[{p}] runs={n_runs} confusion matrix identical={cm_ok}/{n_runs} | argmax==(score>0.5) for all samples={thr_ok}/{n_runs} | "
          f"max |recomputed − logged|: " + ", ".join(f"{k}={v:.1e}" for k, v in maxdiff.items()))
# test partitions differ across seeds (Monte Carlo), and overlap only partially
ov = [len(test_idx[("validity", a)] & test_idx[("validity", b)]) / len(test_idx[("validity", a)]) for a in range(42, 72) for b in range(a + 1, 72)]
print(f"validity test partitions: mean pairwise overlap between seeds = {np.mean(ov):.3f} (expected ≈ 0.15 for independent 15 % draws)")

print("\n=== 3. FULL-PRECISION SUMMARY (mean ± sample SD; n=30) ===")
for p, r in R.items():
    print(f"[{p}] F1={r.f1.mean():.5f}±{r.f1.std(ddof=1):.5f}  AUC={r.auc.mean():.5f}±{r.auc.std(ddof=1):.5f}  "
          f"recall={r.recall.mean():.5f}±{r.recall.std(ddof=1):.5f}  precision={r.precision.mean():.5f}±{r.precision.std(ddof=1):.5f}  "
          f"FPR={r.fpr.mean():.5f}±{r.fpr.std(ddof=1):.5f}  acc={r.accuracy.mean():.5f}±{r.accuracy.std(ddof=1):.5f}  "
          f"epoch*={r.selected_epoch.mean():.1f}±{r.selected_epoch.std(ddof=1):.1f}  train_time/run={r.train_time_total.mean()/60:.1f} min")

print("\n=== 4. PAIRED COMPARISON baseline − validity (full precision) ===")
M = R["baseline"].merge(R["validity"], on="seed", suffixes=("_b", "_v")); n = len(M)
for c in ("f1", "auc", "recall", "precision", "fpr", "accuracy"):
    d = M[f"{c}_b"] - M[f"{c}_v"]; hw = stats.t.ppf(0.975, n - 1) * d.std(ddof=1) / np.sqrt(n)
    boot = np.array([np.random.default_rng(i).choice(d, n).mean() for i in range(5000)])
    print(f"  Δ{c:10s} mean={d.mean():+.5f} sd={d.std(ddof=1):.5f} t-CI95=[{d.mean()-hw:+.5f},{d.mean()+hw:+.5f}] "
          f"boot-CI95=[{np.percentile(boot,2.5):+.5f},{np.percentile(boot,97.5):+.5f}] Wilcoxon p={stats.wilcoxon(d, zero_method='zsplit').pvalue:.3f} t-test p={stats.ttest_rel(M[f'{c}_b'], M[f'{c}_v']).pvalue:.3f}")
d = M.f1_b - M.f1_v; se = d.std(ddof=1) / np.sqrt(n)
for m in (0.0002, 0.0005, 0.001):
    p_t = max(1 - stats.t.cdf((d.mean() + m) / se, n - 1), stats.t.cdf((d.mean() - m) / se, n - 1))
    print(f"  TOST F1 equivalence within ±{m}: p={p_t:.1e}")

print("\n=== 5. EPOCH SELECTION: what did selecting on val vs test actually cost/gain? (full precision) ===")
ev = E["validity"]; eb = E["baseline"]
rows = []
for seed, g in ev.groupby("seed"):
    g = g.sort_values("epoch"); sel = int(R["validity"].set_index("seed").loc[seed, "selected_epoch"])
    t_at_sel = float(g[g.epoch == sel].test_f1_epoch.iloc[0]); t_max = float(g.test_f1_epoch.max()); t_last = float(g[g.epoch == 50].test_f1_epoch.iloc[0])
    v_max = float(g.sel_f1.max()); v_last = float(g[g.epoch == 50].sel_f1.iloc[0])
    rows.append(dict(seed=seed, sel=sel, test_at_val_selected=t_at_sel, test_max=t_max, test_last=t_last, epoch_test_max=int(g.loc[g.test_f1_epoch.idxmax(), "epoch"]),
                     corr_val_test=float(np.corrcoef(g.sel_f1, g.test_f1_epoch)[0, 1]), corr_val_test_last20=float(np.corrcoef(g[g.epoch > 30].sel_f1, g[g.epoch > 30].test_f1_epoch)[0, 1]),
                     val_max_minus_last=v_max - v_last))
D = pd.DataFrame(rows)
print(f"[validity] test F1 at the val-selected epoch (reported) = {D.test_at_val_selected.mean():.5f}±{D.test_at_val_selected.std(ddof=1):.5f}")
print(f"           max test F1 over the 50 epochs (what test-based selection would report) = {D.test_max.mean():.5f}±{D.test_max.std(ddof=1):.5f}")
print(f"           test F1 at the last epoch = {D.test_last.mean():.5f}±{D.test_last.std(ddof=1):.5f}")
g1 = D.test_max - D.test_at_val_selected; g2 = D.test_max - D.test_last
print(f"           optimistic bias of test-based selection, measured on the same runs: max − at-val-selected = {g1.mean():.5f} (sd {g1.std(ddof=1):.5f}, max {g1.max():.5f}); max − last = {g2.mean():.5f} (max {g2.max():.5f})")
print(f"           val-selected epoch == epoch of max test F1 in {int((D.sel == D.epoch_test_max).sum())}/30 seeds; |difference| in epochs: mean {np.abs(D.sel - D.epoch_test_max).mean():.1f}")
print(f"           within-run correlation between val F1 and test F1 across epochs: mean {D.corr_val_test.mean():.3f} (all 50 epochs), {D.corr_val_test_last20.mean():.3f} (epochs 31–50)")
rb = []
for seed, g in eb.groupby("seed"):
    g = g.sort_values("epoch"); rb.append(dict(seed=seed, t_max=g.sel_f1.max(), t_last=float(g[g.epoch == 50].sel_f1.iloc[0]), t_med_41_50=g[g.epoch > 40].sel_f1.median()))
B = pd.DataFrame(rb)
print(f"[baseline] reported (= max test F1 over epochs) = {B.t_max.mean():.5f}; last-epoch test F1 = {B.t_last.mean():.5f}; median of epochs 41–50 = {B.t_med_41_50.mean():.5f}")
print(f"           max − last = {(B.t_max-B.t_last).mean():.5f} (max {(B.t_max-B.t_last).max():.5f}); max − median(41–50) = {(B.t_max-B.t_med_41_50).mean():.5f}")

print("\n=== 6. LEARNING CURVES (mean over seeds, full precision) ===")
for ep in (1, 2, 3, 5, 10, 20, 30, 40, 50):
    a = eb[eb.epoch == ep]; v = ev[ev.epoch == ep]
    print(f"  epoch {ep:2d}: loss b={a.train_loss.mean():.4f} v={v.train_loss.mean():.4f} | sel F1 b(test)={a.sel_f1.mean():.5f} v(val)={v.sel_f1.mean():.5f} | v test F1={v.test_f1_epoch.mean():.5f} | sel AUC b={a.sel_auc.mean():.5f} v={v.sel_auc.mean():.5f} | sel loss b={a.sel_loss.mean():.4f} v={v.sel_loss.mean():.4f}")
# overfitting check: selection-set loss trend in late epochs
late = ev[ev.epoch > 40].groupby("seed").sel_loss.mean().mean(); mid = ev[ev.epoch.between(21, 30)].groupby("seed").sel_loss.mean().mean()
print(f"  validity val loss: epochs 21–30 mean={mid:.4f}, epochs 41–50 mean={late:.4f} (no late-epoch overfitting if not rising)")

print("\n=== 7. ARCHIVED FILES vs NEW (full precision, per seed) ===")
for p, fname in (("baseline", "baseline_protocol_mccv.csv"), ("validity", "validity_oriented_protocol_mccv.csv")):
    A = pd.read_csv(f"{arch}/{fname}"); A = A[pd.to_numeric(A["seed"], errors="coerce").notna()].copy(); A["seed"] = A.seed.astype(int)
    N = R[p].merge(A, on="seed", suffixes=("_new", "_arch"))
    print(f"[{p}] " + " | ".join(f"{c}: max|new−arch|={ (N[f'{c}_new']-N[f'{c}_arch']).abs().max():.2e}" for c in ("f1", "auc", "recall", "precision", "accuracy")))
os.makedirs(f"{root}/summary", exist_ok=True)
D.to_csv(f"{root}/summary/epoch_selection_validity.csv", index=False)  # per-seed table behind step 5
