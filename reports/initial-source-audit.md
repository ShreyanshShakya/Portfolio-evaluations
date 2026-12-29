# Initial Portfolio Source Audit

Audit date: 2026-12-29  
Scope: public default-branch README review only. This is a triage document, not a full code/data/checkpoint audit.

## Summary

| Project | Source repository | Initial finding | Next evidence required |
|---|---|---|---|
| AgentForge | https://github.com/ShreyanshShakya/agentforge | Local Ollama multi-agent project; default structured workflow differs from opt-in autonomous mode. Python syntax/import/pytest repair path is documented; integration checks are opt-in. | Inspect orchestration, model-call logging, repair controls, validators, test harness, and run artifacts. |
| RealtyAI | https://github.com/ShreyanshShakya/RealtyAI | README documents 29 verified DarGlobal records in deployed RAG-ready corpus; Wasalt is not indexed. | Inspect corpus JSONL, chunking/index builder, retrieval/reranking, query pipeline, and tests. Build relevance-labeled query set. |
| Brain Tumor Segmentation | https://github.com/ShreyanshShakya/Brain-Tumor-Segmentation-using-3D-U-Net-Architectures | README reports validation Dice 0.8256 and IoU 0.7575; describes BraTS 2020, patient-wise 80/20 split, seed 42, 128-cubed patches, and three architectures. | Verify notebook code, patient lists, checkpoints, metric aggregation/regions, full-volume inference, and whether reported values can be reproduced. |
| Autobot | https://github.com/ShreyanshShakya/Autotbot | README describes authenticated tool-using workspace agent with per-user tool registry, approval gates, and Google Workspace integrations. | Inspect current tool registry and task flow, test fixtures, authorization matrix, audit logs, and deterministic fake-provider harness. Never benchmark against production accounts. |
| Speech Emotion Recognition | https://github.com/ShreyanshShakya/EmotionRecognition | README describes RAVDESS, 39 MFCC/delta/delta-delta channels, PCA, and a compact CNN. It explicitly documents augmentation before split, PCA fit before split, and test-set reuse as validation. | Rebuild leakage-free actor-wise split from original recordings; verify notebook, model artifact, missing PCA artifact, and training history. |
| Weather Prediction | https://github.com/ShreyanshShakya/Weather-Prediction | README describes next-day average-temperature forecasting, city-specific XGBoost models, Kaggle training workflow, and Hugging Face model distribution. | Inspect notebook, feature/target construction, temporal split, model registry identifiers, per-city coverage, and reproducible inference data. |

## Immediate risks and decisions

### Speech Emotion Recognition

The current notebook protocol is not suitable for a clean independent test estimate as described in the project README: augmentation occurs before random splitting, PCA is fit before splitting, and the held-out test partition is reused as validation data. Treat the paper's 72% as a publication-reported result only. The new benchmark must split original recordings by actor before augmentation, fit PCA on training data only, use a distinct validation set, and evaluate once on an untouched test set.

The repository README reports a 3,841,176-byte CNN HDF5 artifact but says the matching PCA transformer is not included. A raw-audio inference reproduction may therefore require recovering the exact PCA artifact or retraining the pipeline.

### RealtyAI

The corpus size must be counted from the actual versioned JSONL and index, not inferred from scraper URL counts. The current README says 29 verified DarGlobal records and explicitly excludes Wasalt from the deployed RAG corpus. The benchmark should test abstention for unsupported fields and out-of-corpus projects.

### Brain Tumor Segmentation

Treat 0.8256 Dice and 0.7575 IoU as reported validation claims, not independently verified results. Confirm whether metrics are foreground aggregate or per-region, how empty masks are handled, and whether evaluation is patch-wise or full-volume. The README describes a patient-wise split; verify the actual split file and notebook implementation.

### AgentForge

Benchmark the structured project-generation workflow first. Keep autonomous mode separate. The README explicitly limits the core repair checks to Python syntax/import/pytest; runtime startup, dependency installation, and API probes require the optional integration phase. Do not compare conditions until the code can reliably isolate single-agent, multi-agent without repair, and full repair behavior.

### Autobot

Measure deterministic tool execution and LLM tool selection separately. Model-proposed actions must be scored against expected tool name/arguments, while backend authorization and approval checks should be tested with isolated test identities and fake/local providers. Do not issue real emails, create real calendar events, or modify real user files during benchmarks.

### Weather Prediction

The project targets next-day average temperature and distributes city-specific models. A random row split would risk temporal leakage. Define a chronological holdout and a separate held-out-city test; record target units, feature availability at forecast time, and city-specific sample counts.

## Audit status

This document records README-level claims and known protocol risks only. No training, inference, retrieval, or benchmark run has been executed yet. No metric in this document is marked reproduced.

## AgentForge deeper source audit — 2026-12-29

Reviewed the structured CLI entry point, configuration, base-agent wrapper, file generator, and test pipeline at the inspected default-branch source revision `5abdc21a5de4ec03dc94237f1d2e9500477f5b4e`.

- Default planner model: `qwen2.5:3b`; default coder model: `qwen2.5-coder:7b`.
- Default `MAX_RETRIES=3`; setting it to zero disables the source-code Fixer loop. The test-generator's own syntax regeneration remains active.
- Default file-generation parallelism is four; pilot pins one worker.
- BaseAgent uses Ollama's Python client and discards usage metadata in the product path. The evaluation wrapper captures timing and response usage fields where Ollama exposes them.
- `generate_all_files` returns per-file success, attempt count, and final error, which the evaluation wrapper records.
- A fresh output/cache/repair-history directory is used for every run; cache reads are disabled.
- The benchmark pilot is limited to single-module Python function tasks. It does not claim to evaluate the autonomous loop or multi-file system design quality.

The new benchmark suite contains eight tasks and a benchmark-authored scorer. The scorer and runner passed Python AST syntax checks in the connected notebook kernel. The scorer was also smoke-tested against seven temporary reference implementations successfully; the eighth temporary reference implementation used in that check had an error in the test snippet itself, so that check is not treated as a scorer defect or a benchmark result. No AgentForge-generated output has been evaluated yet.

### Colab runtime verification

The runtime currently exposed to the connected notebook session reports `accelerator=NONE`, PyTorch `2.14.1+cpu`, `torch.cuda.is_available() == False`, and no `nvidia-smi` executable. A T4 runtime creation request through the connected service returned service-unavailable. The benchmark runner therefore blocks execution until a CUDA runtime is actually connected.
