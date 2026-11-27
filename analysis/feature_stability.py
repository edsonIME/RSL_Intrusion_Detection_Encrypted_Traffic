"""Preprocessing audit trail of the instrumented campaign (paragraph "Why the two protocols coincide").

Loads the checkpoints ``<root>/{baseline,validity}/checkpoints/seed_<s>.pt`` and reports,
for matched seeds, the agreement between the two protocols' selected feature sets
(Jaccard index, identical sets, identical order), the number of features selected in all
30 seeds, and the agreement of the Min-Max parameters fitted by each protocol on the
common features: for every (feature, seed) pair, whether the minimum and the maximum
fitted on the full data (baseline) equal those fitted on the training partition
(validity-oriented), and the distribution of the relative range difference (median,
mean, 95th percentile, maximum).  The median alone is not informative here: it is
zero because most pairs coincide, while about a third of the pairs differ, sometimes
substantially, when the extreme value of a heavy-tailed feature falls in a held-out
partition.

Usage::

    python analysis/feature_stability.py results/instrumented
"""
import sys, numpy as np, torch

if len(sys.argv) != 2:
    sys.exit("usage: python analysis/feature_stability.py <results/instrumented>")
root = sys.argv[1]
def load(p, seed):
    path = f"{root}/{p}/checkpoints/seed_{seed}.pt"
    try:
        import numpy.core.multiarray as ma
        torch.serialization.add_safe_globals([np.ndarray, np.dtype, ma._reconstruct, np.dtypes.Float64DType, np.dtypes.Int64DType])
        return torch.load(path, map_location="cpu", weights_only=True)
    except Exception:
        return torch.load(path, map_location="cpu", weights_only=False)  # user's own artefacts
jac, same_order, scaler_rel = [], 0, []
pair_rel, min_equal, max_equal = [], 0, 0   # per (feature, seed) pair on the common features
sets_b, sets_v = [], []
for seed in range(42, 72):
    b, v = load("baseline", seed), load("validity", seed)
    sb, sv = set(b["top_columns"]), set(v["top_columns"])
    jac.append(len(sb & sv) / len(sb | sv)); same_order += int(list(b["top_columns"]) == list(v["top_columns"]))
    sets_b.append(sb); sets_v.append(sv)
    # Min-Max parameters on the common features: relative range difference
    common = [c for c in b["top_columns"] if c in sv]
    ib = [list(b["top_columns"]).index(c) for c in common]; iv = [list(v["top_columns"]).index(c) for c in common]
    bmin, bmax = np.asarray(b["scaler_min"])[ib], np.asarray(b["scaler_max"])[ib]
    vmin, vmax = np.asarray(v["scaler_min"])[iv], np.asarray(v["scaler_max"])[iv]
    rb, rv = bmax - bmin, vmax - vmin
    rel = np.abs(rb - rv) / np.where(rb == 0, 1, rb)
    scaler_rel.append(np.median(rel))
    pair_rel.extend(rel.tolist()); min_equal += int((bmin == vmin).sum()); max_equal += int((bmax == vmax).sum())
print(f"top-25 feature sets, baseline vs validity (same seed): Jaccard mean={np.mean(jac):.3f} min={np.min(jac):.3f}; identical sets in {sum(j==1.0 for j in jac)}/30 seeds; identical order in {same_order}/30")
# stability across seeds within each protocol
core_b = set.intersection(*sets_b); core_v = set.intersection(*sets_v); union_b = set.union(*sets_b); union_v = set.union(*sets_v)
print(f"features selected in all 30 seeds: baseline {len(core_b)}, validity {len(core_v)}; ever selected: baseline {len(union_b)}, validity {len(union_v)} (of 29)")
print(f"Min-Max range on common features, median relative difference baseline vs validity: mean over seeds = {np.mean(scaler_rel):.4f} (max {np.max(scaler_rel):.4f})")
pair_rel = np.asarray(pair_rel); n_pairs = len(pair_rel)
print(f"Min-Max parameters on common features, per (feature, seed) pair: {n_pairs} pairs; "
      f"minimum identical in {min_equal} ({100*min_equal/n_pairs:.1f}%), maximum identical in {max_equal} ({100*max_equal/n_pairs:.1f}%); "
      f"range differs in {int((pair_rel > 0).sum())} pairs ({100*(pair_rel > 0).mean():.1f}%)")
print(f"relative range difference over pairs: median {np.median(pair_rel):.4f}, mean {np.mean(pair_rel):.4f}, "
      f"95th percentile {np.percentile(pair_rel, 95):.4f}, max {np.max(pair_rel):.4f}")
print("features ever selected by one protocol but never by the other:", sorted(union_v ^ union_b))
ck = load("validity", 42); print("checkpoint keys:", list(ck.keys()), "| state tensors:", len(ck["state_dict"]), "| attention shape:", np.asarray(ck["attention"]).shape)
