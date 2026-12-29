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

## Colab T4 setup

From a connected Colab T4 notebook, clone this repository or run the setup script:

```bash
!bash /content/portfolio-evaluations/benchmarks/agentforge/setup_colab.sh
```

The setup script checks for `nvidia-smi`, installs AgentForge dependencies and Ollama, starts the Ollama server, and pulls the two model tags used by AgentForge's repository defaults.

Run each arm for the same task in separate invocations:

```bash
%cd /content/portfolio-evaluations
!python benchmarks/agentforge/run_benchmark.py --agentforge-dir /content/agentforge --task-id AF001 --arm single_agent
!python benchmarks/agentforge/run_benchmark.py --agentforge-dir /content/agentforge --task-id AF001 --arm multiagent_no_code_repair
!python benchmarks/agentforge/run_benchmark.py --agentforge-dir /content/agentforge --task-id AF001 --arm multiagent_repair
```

Repeat for `AF002` through `AF008`. Each invocation writes a machine-readable run record and preserves the generated project under the results artifact directory. The runner records the AgentForge checkout commit and whether its working tree is dirty.

The runner applies a common seed and temperature to all Ollama calls, disables cache reads, and sets file-generation workers to one. It refuses CPU-only execution by default. Do not pass `--allow-cpu` for results intended to be compared with the T4 benchmark.

## Output interpretation

- `task_success` is based only on the independent benchmark scorer.
- `pipeline_file_results` are AgentForge's own internal file-level diagnostics.
- `generated_test_placeholder_files` identifies files where AgentForge fell back to a trivial passing test.
- `fixer_calls` and per-file `attempts` describe repair activity.
- `model_calls`, token counters, and latency describe inference cost. Token counters may be unavailable depending on the Ollama response/runtime version.
- `execution_error` records pipeline exceptions; an execution error is not a successful task.

The first pass is a smoke pilot (one trial per task/arm). It is not enough to make a statistical claim about model superiority. After validating the runner and task suite, repeat trials and report per-task paired outcomes and uncertainty.
