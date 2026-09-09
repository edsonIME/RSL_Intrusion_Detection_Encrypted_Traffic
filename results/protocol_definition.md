# Evaluation protocol definition

This document records the two composite evaluation protocols used in the Section 7.2 case study.

The case study is **descriptive rather than causal**. Multiple methodological choices differ jointly between the protocols, so the observed F1 difference cannot be attributed to any one component without a dedicated ablation design.

## Common elements

Both protocols use:

- Task 2: benign versus malicious DoH classification;
- the same Task-2 input CSV files;
- 29 candidate statistical traffic features after metadata exclusion;
- Random Forest feature importance to select the top 25 features;
- a 5×5 feature-image representation;
- a 2-D CNN with 32, 64, and 128 convolutional channels;
- static feature-importance-guided attention;
- dropout = 0.3;
- batch size = 32;
- Adam optimizer;
- learning rate = 0.001;
- 50 epochs;
- 200 Random-Forest estimators in the task-specific reimplementation;
- two output logits with cross-entropy loss;
- `argmax` as the decision rule, with no post-hoc threshold optimization;
- no class resampling or class rebalancing;
- 30 Monte Carlo repetitions using seeds 42–71.

## Baseline protocol

1. Load and sanitize the Task-2 data.
2. Fit Random Forest feature selection on the full dataset.
3. Select the top 25 features.
4. Fit Min-Max scaling on the full dataset.
5. Reshape the selected features to 5×5 inputs.
6. Create a stratified 80/20 train/test split.
7. Train for 50 epochs.
8. Evaluate test-set F1 after every epoch and retain the epoch with the highest test F1.
9. Evaluate the retained state on the same test partition.

Reported partition counts:

- train: 215,716 = 15,844 benign + 199,872 malicious;
- test: 53,929 = 3,961 benign + 49,968 malicious.

## Validity-oriented protocol

1. Load and sanitize the Task-2 data.
2. Create a stratified 70/15/15 train/validation/test split.
3. Fit Random Forest feature selection using training data only.
4. Select the top 25 features and apply the same selection to validation/test.
5. Fit Min-Max scaling using training data only and transform validation/test.
6. Reshape the selected features to 5×5 inputs.
7. Train for 50 epochs.
8. Evaluate validation-set F1 after every epoch and retain the epoch with the highest validation F1.
9. Evaluate the retained state once on the held-out test partition.

Reported partition counts:

- train: 188,751 = 13,863 benign + 174,888 malicious;
- validation: 40,447 = 2,971 benign + 37,476 malicious;
- test: 40,447 = 2,971 benign + 37,476 malicious.

## Scope statement

The repository implements a **Task-2-specific reimplementation**, not the complete simultaneous three-task MTL-DoHTA framework. The numerical comparison is intended to illustrate sensitivity to evaluation-protocol design. It should not be interpreted as evidence that any individual protocol component caused the observed performance difference or that the original study contained data leakage.
