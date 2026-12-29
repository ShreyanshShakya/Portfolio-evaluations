# AgentForge AF007 Repair-Feedback Regression — 2026-12-29

## Objective

Verify that benchmark-authored acceptance failures are fed back into AgentForge's existing Fixer loop, that the no-repair control remains free of Fixer calls, and that generated-test collection failures are reported rather than silently treated as meaningful validation.

## Implementation under test

- AgentForge working branch: `fix/benchmark-repair-feedback`
- AgentForge base commit: `db6b08da06846852864a7c27437da157cd08f43c`
- Evaluation harness branch: `eval/agentforge-matrix-2026-12-29`
- Environment: Colab Tesla T4 (15 GiB), Python 3.13.18
- Planner/coder model: `qwen2.5:3b` / `qwen2.5:3b`
- Sampling: seed 42, temperature 0.0
- Task: AF007 — missing ranges, 5 independent acceptance cases

The working tree was dirty for these runs because the changes were being tested before a commit. The source commit field therefore identifies the base commit, not a committed implementation revision.

## Regression results

| Arm | Run ID | Wall time | Model calls | Fixer calls | Independent score |
|---|---|---:|---:|---:|---:|
| Multi-agent, no code repair | `20261229T173020Z-437510b3` | 54.263 s | 9 | **0** | **3/5 (60%)** |
| Multi-agent, repair enabled | `20261229T173549Z-25e44b30` | 54.525 s | 15 | **3** | **3/5 (60%)** |

Both run records and their generated project artifacts are preserved under `evaluations/agentforge/results/`.

## Findings

1. **Acceptance feedback reaches the Fixer.** The repair arm reported `BENCHMARK_FAILURE` with the independent scorer's failed cases and invoked Fixer three times. The pipeline result recorded three repair attempts.
2. **The control arm remains clean.** The no-repair arm recorded zero Fixer calls while still receiving an independent acceptance verdict.
3. **Repair activation is not repair efficacy.** AF007 remained at 3/5 after three Fixer attempts. The current result confirms the feedback path works; it does not show that the Fixer can reliably correct this task.
4. **Generated-test collection is separately diagnosed.** The repair run recorded `test_collection_error` on all four validation passes. The generated test module imported helper names that were not part of the trusted reference implementation, so pytest could not collect the suite. These tests were not treated as oracle-validated.
5. **Independent scoring is process-isolated.** Repeated scoring now runs in a fresh interpreter. This prevents candidate module import side effects (including duplicate global Prometheus metric registration) from contaminating subsequent retry/final scores. Two consecutive scorer calls on the same candidate returned the same 3/5 result.
6. **Placeholder tests are not accepted as meaningful tests.** Explicit placeholder suites and zero-test collection are excluded from the oracle validation path; benchmark acceptance remains the validation signal when the test suite is unusable.

## Verification

- `pytest -q tests/test_benchmark_validation_hooks.py`: **4 passed**
- `py_compile` for `pipeline/tester.py`, `pipeline/generator.py`, the new test module, and the benchmark runner: **passed**
- `git diff --check` in both repositories: **passed**
- AF007 repair regression: **3 Fixer calls**, 3/5 acceptance cases
- AF007 no-repair control: **0 Fixer calls**, 3/5 acceptance cases

## Limitations and next step

This is a one-task, one-trial-per-arm diagnostic regression, not a statistically meaningful comparison or a full benchmark rerun. The two arms also produce stochastic model outputs despite fixed seed and temperature. The next engineering target is to constrain generated tests to the task's public contract (rather than hallucinated helper APIs), then run multiple AF007 trials before expanding to AF001–AF008.
