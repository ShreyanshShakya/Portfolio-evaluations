# Weather Prediction Evaluation

**Status:** Planned — source audit not yet performed.

## Scope
Validate forecast error and generalization across time and geography.

## Planned metrics
MAE, RMSE, and R²; MAPE only where target values make it meaningful and stable. Report per-city and seasonal breakdowns, training time, inference latency, and model size.

## Protocol requirements
Use chronological splits for forecasting and a separate held-out-city evaluation for geographic generalization. Check target units, duplicate timestamps, missingness, temporal leakage, and whether features would be available at prediction time.

## Results
Historical metrics are not verified until dataset, split, target definition, and evaluation code are inspected.
