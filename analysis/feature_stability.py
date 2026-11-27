"""Preprocessing audit trail of the instrumented campaign (paragraph "Why the two protocols coincide").

Loads the checkpoints ``<root>/{baseline,validity}/checkpoints/seed_<s>.pt`` and reports,
for matched seeds, the agreement between the two protocols' selected feature sets
(Jaccard index, identical sets, identical order), the number of features selected in all
30 seeds, and the median relative difference of the Min-Max ranges fitted by each protocol
on the common features.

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
sets_b, sets_v = [], []
for seed in range(42, 72):
    b, v = load("baseline", seed), load("validity", seed)
    sb, sv = set(b["top_columns"]), set(v["top_columns"])
    jac.append(len(sb & sv) / len(sb | sv)); same_order += int(list(b["top_columns"]) == list(v["top_columns"]))
    sets_b.append(sb); sets_v.append(sv)
    # Min-Max parameters on the common features: relative range difference
    common = [c for c in b["top_columns"] if c in sv]
    ib = [list(b["top_columns"]).index(c) for c in common]; iv = [list(v["top_columns"]).index(c) for c in common]
    rb = np.asarray(b["scaler_max"])[ib] - np.asarray(b["scaler_min"])[ib]; rv = np.asarray(v["scaler_max"])[iv] - np.asarray(v["scaler_min"])[iv]
    scaler_rel.append(np.median(np.abs(rb - rv) / np.where(rb == 0, 1, rb)))
print(f"top-25 feature sets, baseline vs validity (same seed): Jaccard mean={np.mean(jac):.3f} min={np.min(jac):.3f}; identical sets in {sum(j==1.0 for j in jac)}/30 seeds; identical order in {same_order}/30")
# stability across seeds within each protocol
core_b = set.intersection(*sets_b); core_v = set.intersection(*sets_v); union_b = set.union(*sets_b); union_v = set.union(*sets_v)
print(f"features selected in all 30 seeds: baseline {len(core_b)}, validity {len(core_v)}; ever selected: baseline {len(union_b)}, validity {len(union_v)} (of 29)")
print(f"Min-Max range on common features, median relative difference baseline vs validity: mean over seeds = {np.mean(scaler_rel):.4f} (max {np.max(scaler_rel):.4f})")
print("features ever selected by one protocol but never by the other:", sorted(union_v ^ union_b))
ck = load("validity", 42); print("checkpoint keys:", list(ck.keys()), "| state tensors:", len(ck["state_dict"]), "| attention shape:", np.asarray(ck["attention"]).shape)
