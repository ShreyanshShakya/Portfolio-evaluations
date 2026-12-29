# Autobot Evaluation

**Status:** Planned — source audit not yet performed.

## Scope
Measure tool-routing and execution correctness, recovery behavior, latency, and authorization/security behavior independently.

## Planned metrics
- Tool selection accuracy and valid-call rate.
- Tool execution success and argument/schema validity.
- Task completion rate and recovery rate after injected tool failures.
- Calls per task, latency, and token usage/cost where available.
- Authorization tests: expected allow/deny outcomes, cross-user isolation, and rejection correctness.

## Protocol requirements
Use a fixed, versioned task suite with explicit expected tool, arguments, side effects, and postconditions. Separate deterministic tool tests from LLM routing tests. Use isolated test accounts/data; never run destructive tests against production services.

## Results
No metrics have been verified in this repository yet.
