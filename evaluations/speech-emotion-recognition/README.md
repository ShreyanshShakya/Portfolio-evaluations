# Speech Emotion Recognition Evaluation

**Status:** Planned — source audit not yet performed.

## Scope
Reproduce classification performance and test speaker-independent generalization and feature ablations.

## Planned metrics
Accuracy, macro-F1, weighted-F1, per-class precision/recall/F1, confusion matrix, model parameter count, serialized size, and inference latency.

## Protocol requirements
Use speaker-independent splits where the dataset supports speaker IDs. Fit normalization, feature selection, PCA, and other learned preprocessing on training data only. Compare MFCC-only, MFCC+delta, and MFCC+delta+delta-delta under identical splits and model budgets.

## Results
Historical accuracy claims are not independently verified yet.
