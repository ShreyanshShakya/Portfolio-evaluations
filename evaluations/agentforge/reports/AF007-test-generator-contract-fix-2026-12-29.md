# AgentForge Test-Generator Source-API Contract Fix — 2026-12-29

## Problem

AF007 generated tests imported guessed helper names such as `find_missing` and `find_range`, even when those names were absent from the trusted reference implementation. Such tests failed during pytest collection or exercised behavior outside the benchmark contract.

## Changes

AgentForge branch: `fix/benchmark-repair-feedback`

- Tightened `TestGeneratorAgent` instructions: tests may import/call only public top-level symbols actually defined in the supplied source code.
- Added deterministic AST-based source API inspection in `pipeline/tester.py`.
- Added `_invalid_source_imports` to detect nonexistent imports from the source module, including wildcard imports that cannot be verified.
- Added up to three generation attempts. If the model invents a source import, it receives explicit feedback listing the invalid symbol and the allowed public API. Subsequent attempts bypass cache.
- When the benchmark supplies a trusted oracle, test generation and syntax regeneration use the oracle's public API inventory rather than candidate-only helper functions. This prevents tests from depending on implementation-specific helpers.
- If the model continues to violate the contract, the suite is marked as a placeholder and excluded from meaningful test validation rather than being treated as passing evidence.

## Verification

- Focused validation tests: **6 passed**.
- Python compilation checks for `agents/test_generator.py`, `pipeline/tester.py`, `pipeline/generator.py`, and the new tests: passed.
- `git diff --check`: passed.
- AF007 repair regression: run `20261229T174649Z-431c09d0`.
- Generated test file imports only `find_missing_ranges`, the sole public function in the trusted AF007 reference. No invented `find_missing` / `find_range` imports remain.
- The trusted oracle rejected the generated suite because some model-derived expected values were incorrect. This is an independent test-quality issue, not a source-import/collection failure. The independent benchmark scorer remained authoritative: **3/5 cases passed**, with three Fixer calls.

## Limitations

The AF007 result is one diagnostic trial. The full repository-wide `pytest -q` command is not a valid clean-suite signal in this checkout: it collects pre-existing nested example-project tests and reports unrelated import/dependency/syntax failures under `example/todo_fastapi_example/project/tests`. The focused regression suite is the relevant verification for this change.

This patch fixes hallucinated source API imports. It does not yet guarantee that model-generated expected values are correct; trusted-oracle validation continues to reject such tests safely.
