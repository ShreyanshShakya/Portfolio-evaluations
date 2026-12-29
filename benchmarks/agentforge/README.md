# AgentForge Benchmark Pilot

**Suite:** `agentforge-python-functions-v1`  
**Status:** Protocol scaffolded; no benchmark runs completed.

## Purpose

Compare three controlled execution conditions on the same single-module Python tasks:

1. **Single-agent baseline:** one coder-model call generates `solution.py`.
2. **Multi-agent without code repair:** AgentForge's structured planning/generation pipeline with `config.MAX_RETRIES = 0`.
3. **Full multi-agent:** the same pipeline with the repository default bounded repair loop (`MAX_RETRIES = 3`).

The no-repair condition disables the source-code fixer loop only. AgentForge's test-generator may still regenerate malformed generated tests. Record that behavior separately.

## Pilot suite

Eight tasks are defined in `tasks.json`: duration parsing, interval merging, top-k word counts, monthly transaction aggregation, bracket validation, order-preserving deduplication, missing integer ranges, and discounted-price calculation.

Each task requires a root-level `solution.py` with one specified public function. The task suite contains fixed inputs, expected outputs, and expected exceptions.

## Independent scoring

`score.py` loads the candidate `solution.py` and executes benchmark-authored cases. It does not read or trust AgentForge-generated test files. A run receives `all_tests_pass = true` only when every independent case passes.

Example:

```bash
python benchmarks/agentforge/score.py --task-id AF001 --project-dir path/to/output/project
```

## Run protocol

- Use the same AgentForge source commit, Ollama version, planner model, coder model, model quantization, task text, and environment across conditions.
- Disable cache reads for all conditions; use a fresh isolated output directory per run.
- Set `MAX_WORKERS=1` for the initial pilot to reduce scheduling variability.
- Keep integration testing off for this function-level pilot; all acceptance tests are external and deterministic.
- Capture all model calls, agent names, model identifiers, prompt/completion token counts when exposed, model durations, wall-clock time, per-file repair attempts, generated artifacts, internal validator outcomes, and independent scorer output.
- Never count AgentForge's own generated tests as the primary correctness metric.
- Keep one run per task/condition for the smoke pilot. Expand to repeated trials only after the harness and environment are stable.

## Pilot metrics

- Task success rate: independently scored tasks with all cases passing / all attempted tasks.
- Case pass rate: total independent cases passed / total independent cases executed.
- Repair incidence: tasks/files invoking the Fixer.
- Repair success: initially failing files that pass AgentForge's internal validation after repair; report separately from independent task success.
- Regression incidence: cases passing before a repair but failing after it, where pre/post artifacts are captured.
- Wall-clock latency and per-agent model-call latency.
- Model calls and token counts, if returned by Ollama. Missing usage fields must be recorded as unavailable, not estimated.
- Pipeline completion and internal validator outcomes, reported as diagnostic metrics only.

## Known scoring caveat

AgentForge's `pipeline/tester.py` writes a minimal passing placeholder test if generated test code remains syntactically invalid after regeneration. The independent acceptance suite prevents this from inflating the benchmark task-success metric. Record placeholder detection and generated-test quality separately.

## Current environment blocker

The connected Colab runtime inspected on 2026-12-29 reports a CPU-only runtime (`accelerator=NONE`, PyTorch CPU build, no `nvidia-smi`). A T4 runtime creation request through the connected Colab service returned service-unavailable. Do not start the timed benchmark until a T4 is confirmed by `torch.cuda.is_available()` and `nvidia-smi`.

## Result status

No AgentForge benchmark result is available yet. This directory contains only the benchmark specification and scorer.
