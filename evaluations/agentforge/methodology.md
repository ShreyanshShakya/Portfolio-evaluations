# AgentForge Benchmark Methodology

## Evaluation question

Does the multi-agent workflow improve independently verified software-task completion compared with a single-agent baseline, and what additional latency, model usage, and failure modes does orchestration introduce?

## Scope boundaries

The current project documentation distinguishes:
- Structured project-generation workflow (default).
- Opt-in autonomous goal loop (`--autonomous`).
- Python syntax/import/pytest checks in the core repair path.
- Dependency installation, generated-project startup checks, and API probes only when `--integration` is enabled.
- Multi-language generation, for which the same Python-specific validation depth must not be assumed.

The initial benchmark will target the structured Python project-generation workflow. Autonomous mode and non-Python languages should be separate benchmark tracks.

## Conditions

A. **Single-agent baseline** — one model/agent receives the task and produces the project; apply the same independent acceptance tests.

B. **Multi-agent, repair disabled** — run the planning/architecture/coding workflow but disable or bypass iterative repair using a documented, verified configuration. Do not assume a disable switch exists until source inspection confirms it.

C. **Full pipeline** — standard multi-agent workflow with its bounded validation/repair path enabled.

If the codebase cannot cleanly isolate condition B, document the implementation limitation rather than modifying behavior invisibly.

## Task suite

Build a versioned suite of 30–50 small-to-medium Python software tasks for the pilot. Each task must include:
- Stable task ID and concise requirement.
- Initial repository/project state and allowed tools.
- Explicit acceptance criteria and executable tests.
- Difficulty label (easy/medium/hard) and task category.
- Timeout, maximum model-call/repair budget, and environment constraints.
- Expected side effects and forbidden behaviors, where relevant.

Cover CLI utilities, pure-Python libraries, data transformation, API/service scaffolds, and bug-fix tasks. Avoid tasks whose acceptance criteria depend on subjective style alone.

## Primary metrics

- **Task success rate:** fraction of tasks meeting all predeclared acceptance criteria.
- **All-tests-pass rate:** fraction whose independent benchmark test suite passes completely.
- **Regression rate:** fraction that initially pass a check but fail after a later generation/repair step, measured from recorded checkpoints.
- **Repair success rate:** fraction of failed validation states that become passing after a repair attempt.
- **Human intervention rate:** fraction requiring manual edits or operator intervention beyond benchmark setup.
- **Repair iterations:** distribution of repair attempts per task, including zero.
- **Latency:** wall-clock time from task submission to final artifact, with setup/model warm-up measured separately.
- **Model usage:** prompt/completion tokens and model-call count when reliably exposed by the runtime. If token usage is unavailable, record that explicitly; do not infer it from text length.

Report numerator and denominator alongside percentages. Report per-task outcomes, not only aggregate scores.

## Controlled variables

Keep model identifiers/tags, Ollama version, prompts, context limits, temperature and other sampling parameters, tool access, task budget, timeout, hardware, and benchmark tests fixed across conditions wherever feasible. Record deviations. Randomize or rotate condition order to reduce order and warm-cache effects. Use repeated trials for stochastic model behavior; begin with 3 trials/task/condition if budget permits, then expand based on observed variance.

## Execution and scoring

1. Freeze task-suite version and acceptance tests before the run.
2. Capture source commit and clean/dirty working-tree state.
3. Run each condition in a fresh isolated workspace.
4. Save full event logs, model/config identifiers, generated artifact tree, validation output, and timings.
5. Execute acceptance tests independently after the agent finishes.
6. Score each task from machine-verifiable criteria; blinded human review may supplement but not replace executable checks.
7. Record timeouts, tool errors, incomplete outputs, and invalid projects as failures under predeclared rules.
8. Do not silently rerun failed trials. Any rerun must have a new run ID and a documented reason.

## Analysis

For each condition, report task success and all-tests-pass with confidence intervals; report paired per-task differences between conditions. Break down outcomes by difficulty and task category. Summarize latency and usage with median, interquartile range, mean, and standard deviation where distributions warrant. Include failure taxonomy and representative examples. Avoid claiming statistical significance from a small pilot.

## Reproducibility artifacts

Store task definitions and acceptance tests, frozen configs, source commit, environment manifest, per-run JSON, raw logs, generated project artifacts (or stable artifact references), scorer output, and analysis notebook/script. Never commit secrets or user data.

## Acceptance gate before publication

No headline metric is publishable until:
- The tested source commit and exact configuration are recorded.
- Task suite and acceptance tests are versioned.
- All task outcomes are traceable to raw run artifacts.
- Independent scoring is rerunnable.
- Exclusions and failed runs are disclosed.
- Limitations, model dependence, and validation scope are stated.
