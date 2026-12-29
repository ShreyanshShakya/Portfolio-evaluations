# AgentForge Evaluation

**Status:** Planned — source audit not yet performed.

## Scope
Evaluate whether the multi-agent workflow improves software-task completion over controlled simpler baselines, and quantify the cost and reliability of repair/validation.

## Planned conditions
1. Single-agent baseline.
2. Multi-agent workflow without repair loop.
3. Full multi-agent workflow with repair and validation.

These conditions must use matched tasks, model versions, tool permissions, context limits, and execution budgets wherever possible.

## Primary metrics
- Task success rate (predefined acceptance criteria).
- All-tests-pass rate and regression rate.
- Repair success rate, repair attempts, and iterations.
- Human intervention rate.
- End-to-end latency and model/token cost where available.

## Dataset and protocol
Create a versioned task set with difficulty labels and deterministic setup. Record task prompts, initial repository state, acceptance tests, timeout/budget, and trial seed. Do not count a task as successful solely because the agent reports success; execute acceptance tests independently.

## Results
No metrics have been verified in this repository yet.
