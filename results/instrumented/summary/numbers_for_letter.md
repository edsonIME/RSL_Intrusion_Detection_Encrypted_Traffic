# Numbers for the response letter (auto-generated — verify before pasting)

## Baseline protocol (n = 30 runs, seeds 42–71)
- F1 = 0.9990 ± 0.0002; AUC = 0.9996 ± 0.0002; recall = 0.9991 ± 0.0003; precision = 0.9990 ± 0.0003; accuracy = 0.9982 ± 0.0004
- confusion counts (mean ± SD): TN 3909.3667 ± 14.6204, FP 51.6333 ± 14.6204, FN 45.2667 ± 14.4292, TP 49922.7333 ± 14.4292
- selected epoch 44.1333 ± 4.3844; all-malicious reference F1 = 0.9619; random-half reference F1 = 0.6495
- self-consistency: 30/30 runs with AUC inside the operating-point bounds; 0 argmax/threshold mismatches in total

## Validity-oriented protocol (n = 30 runs, seeds 42–71)
- F1 = 0.9990 ± 0.0003; AUC = 0.9997 ± 0.0002; recall = 0.9991 ± 0.0004; precision = 0.9989 ± 0.0004; accuracy = 0.9982 ± 0.0005
- confusion counts (mean ± SD): TN 2931.3667 ± 13.2209, FP 39.6333 ± 13.2209, FN 33.9000 ± 13.6441, TP 37442.1000 ± 13.6441
- selected epoch 45.6333 ± 4.1728; all-malicious reference F1 = 0.9619; random-half reference F1 = 0.6495
- self-consistency: 30/30 runs with AUC inside the operating-point bounds; 0 argmax/threshold mismatches in total

## Paired comparison (baseline − validity, matched seeds)
- ΔF1 = +0.0000 ± 0.0003 (95 % CI -0.0001 to +0.0001; Wilcoxon p = 0.871; n = 30)