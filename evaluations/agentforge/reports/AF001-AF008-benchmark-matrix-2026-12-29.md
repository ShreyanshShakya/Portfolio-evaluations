# AgentForge AF001–AF008 benchmark matrix

**Run date:** 2026-12-29  |  **GPU:** NVIDIA Tesla T4 (15 GB)  |  **Models:** `qwen2.5:3b` for planner/coder  |  **Seed:** 42  |  **Temperature:** 0.0

## Method

- Eight benchmark tasks (AF001–AF008), each evaluated with three arms: single-agent, multi-agent without code repair, and multi-agent with code repair (24 runs total).
- Independent acceptance scorer is the primary outcome. Each task has a different number of acceptance cases; aggregate pass rate is total passed cases divided by total cases (51).
- Multi-agent generated tests are checked against a benchmark-authored trusted reference before they can trigger repair. Rejected suites are marked unreliable and do not trigger a code repair.
- AgentForge checkout was dirty at the recorded commit `5abdc21a5de4ec03dc94237f1d2e9500477f5b4e`; experimental changes were active. Results are not a clean-commit release benchmark.
- All run JSON records and project artifacts are preserved under `evaluations/agentforge/results/`.

## Aggregate results

| Arm | Runs | Independent cases passed | Aggregate pass rate | Tasks fully passed | Wall time total | Fixer calls |
|---|---:|---:|---:|---:|---:|---:|
| single_agent | 8 | 30/51 | 58.8% | 2/8 | 18.8s | 0 |
| multiagent_no_code_repair | 8 | 27/51 | 52.9% | 3/8 | 607.2s | 0 |
| multiagent_repair | 8 | 35/51 | 68.6% | 2/8 | 453.2s | 0 |

## Per-task results

| Task | Single-agent | Multi-agent, no repair | Multi-agent, repair |
|---|---:|---:|---:|
| AF001 | 6/11 | 1/11 | 6/11 |
| AF002 | 7/7 | 7/7 | 6/7 |
| AF003 | 2/5 | 0/5 | 5/5 |
| AF004 | 3/5 | 0/5 | 3/5 |
| AF005 | 0/7 | 7/7 | 7/7 |
| AF006 | 4/4 | 4/4 | 0/4 |
| AF007 | 2/5 | 2/5 | 2/5 |
| AF008 | 6/7 | 6/7 | 6/7 |

## Generated-test reliability

Across multi-agent runs, the oracle diagnostics were:
- `rejected_unreliable_tests`: 16
- `oracle_validated`: 3

These are diagnostic events, not necessarily unique runs: AF004 in the no-repair arm emitted multiple test-generation attempts. Single-agent runs do not generate AgentForge pytest suites and are not applicable.

## Interpretation and limitations

- Multi-agent with repair achieved 35/51 independent cases (68.6%), versus 27/51 (52.9%) without repair and 30/51 (58.8%) for the single-agent baseline. This is a descriptive result from one run per task/arm, not a statistically reliable estimate.
- The repair arm made **zero Fixer calls across all eight tasks**. Therefore this matrix does not measure the effectiveness of the repair agent; the trusted-oracle gate rejected most generated suites, and in some cases the accepted generated tests did not expose defects caught by the independent scorer.
- Oracle validation checks whether generated tests agree with a reference implementation on their chosen examples. It does not establish test completeness or coverage. AF007 demonstrates this limitation: its generated suite was oracle-validated, yet the candidate scored only 2/5 independently.
- Model output varied between arms despite fixed seed and temperature. Treat this as a single-run pilot; repeat each condition multiple times before drawing strong conclusions.
- The AF003 repair run scored 5/5 in this matrix. Earlier AF003 runs remain preserved separately and are not overwritten.

## Reproduction

Run `benchmarks/agentforge/run_benchmark.py` once per task and arm with `--planner-model qwen2.5:3b --coder-model qwen2.5:3b --seed 42 --temperature 0`. The full run IDs, timing, token usage, oracle diagnostics, and artifact paths are in the JSON records.

