# Portfolio Evaluations

A reproducible, evidence-backed evaluation hub for AI/ML portfolio projects.

## Objectives

- Reproduce and validate metrics already reported by each project.
- Run controlled baselines, ablations, and comparative experiments.
- Record environment, dataset provenance, configuration, source revision, raw outputs, and analysis.
- Publish only metrics traceable to experiment artifacts.

## Projects

| Project | Evaluation focus | Status |
|---|---|---|
| [AgentForge](evaluations/agentforge/) | Agent task success, test pass rate, repair effectiveness, latency, token usage | Protocol ready; T4 verification pending |
| [RealtyAI](evaluations/realtyai/) | Retrieval quality, answer quality, abstention, latency | Planned |
| [Brain Tumor Segmentation](evaluations/brain-tumor-segmentation/) | Dice, IoU, class-wise sensitivity/specificity, inference cost | Planned |
| [Autobot](evaluations/autobot/) | Tool selection/execution, recovery, latency, authorization behavior | Planned |
| [Speech Emotion Recognition](evaluations/speech-emotion-recognition/) | Accuracy, macro-F1, speaker-independent generalization, model cost | Planned |
| [Weather Prediction](evaluations/weather-prediction/) | MAE, RMSE, R², temporal/geographic generalization | Planned |

## Repository layout

```text
evaluations/<project>/
  README.md              # Project scope and current verified findings
  methodology.md         # Dataset, splits, protocol, metrics, limitations
  configs/               # Versioned experiment configurations
  results/               # Machine-readable raw and aggregated results
  plots/                 # Generated figures
benchmarks/              # Cross-project experiment registry and comparisons
scripts/                 # Validation, aggregation, and report generation
reports/                 # Cross-project summaries
templates/               # Reusable experiment and result schemas
```

## Evidence and reporting policy

1. Never invent, estimate, or silently carry forward a metric as a verified result.
2. Distinguish **historically reported**, **reproduced**, and **newly measured** results.
3. Record the source commit, dataset/split identity, configuration, seed, software versions, and hardware for every run.
4. Keep raw run-level measurements. Do not store only averages.
5. Report variability (for example mean and standard deviation) when repeated runs are appropriate.
6. Prevent train/test leakage; document split strategy and preprocessing fit boundaries.
7. Record failed and excluded runs with reasons rather than silently deleting them.
8. Do not commit private datasets, credentials, API keys, personal data, or large model/checkpoint files. Store provenance and checksums instead.

## Experiment lifecycle

1. Audit the project repository and existing claims.
2. Define a project-specific protocol and acceptance criteria.
3. Freeze configuration, data split, and source revision.
4. Execute on the recorded environment (Colab where appropriate).
5. Validate raw outputs and compute metrics independently.
6. Review errors, uncertainty, and limitations.
7. Publish a concise project report and update the portfolio claim only after verification.

## Status vocabulary

- **Planned** — not yet audited.
- **Audited** — source and existing claims inspected.
- **Protocol ready** — evaluation design reviewed.
- **Running** — experiments in progress.
- **Reproduced** — historical result reproduced under a documented protocol.
- **Measured** — new result produced and validated.
- **Blocked** — missing data, environment, access, or other dependency.

## Hardware

Experiments may use Google Colab CPU, T4 GPU, or TPU when eligible and technically appropriate. Runtime availability is not guaranteed; checkpoint important work and preserve results outside ephemeral runtime storage.

## License

To be selected.
