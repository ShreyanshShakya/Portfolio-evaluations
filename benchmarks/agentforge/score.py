#!/usr/bin/env python3
"""Run benchmark-authored acceptance cases against a generated solution.py."""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


def load_module(solution_path: Path) -> Any:
    """Load a Python module from a file path."""
    spec = importlib.util.spec_from_file_location("agentforge_candidate_solution", solution_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load candidate module: {solution_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_task(task: dict[str, Any], project_dir: Path) -> dict[str, Any]:
    solution_path = project_dir / "solution.py"
    result = {
        "task_id": task["task_id"],
        "function": task["function"],
        "solution_path": str(solution_path),
        "case_count": len(task["cases"]),
        "passed_cases": 0,
        "failed_cases": [],
        "all_tests_pass": False,
    }
    if not solution_path.is_file():
        result["failed_cases"].append({"case": "module_load", "error": "solution.py not found"})
        return result
    try:
        module = load_module(solution_path)
    except Exception as exc:
        result["failed_cases"].append({"case": "module_load", "error": f"{type(exc).__name__}: {exc}"})
        return result
    function = getattr(module, task["function"], None)
    if not callable(function):
        result["failed_cases"].append({"case": "function_lookup", "error": f"Missing callable {task['function']}"})
        return result

    for index, case in enumerate(task["cases"], start=1):
        try:
            actual = function(*case.get("args", []), **case.get("kwargs", {}))
            if "raises" in case:
                result["failed_cases"].append({
                    "case": index,
                    "error": f"Expected {case['raises']} but returned {actual!r}",
                })
                continue
            if actual != case.get("expected"):
                result["failed_cases"].append({
                    "case": index,
                    "error": f"Expected {case.get('expected')!r}; got {actual!r}",
                })
                continue
            result["passed_cases"] += 1
        except Exception as exc:
            expected_exception = case.get("raises")
            if expected_exception and type(exc).__name__ == expected_exception:
                result["passed_cases"] += 1
            else:
                result["failed_cases"].append({
                    "case": index,
                    "error": f"Unexpected {type(exc).__name__}: {exc}",
                    "expected_exception": expected_exception,
                })

    result["all_tests_pass"] = result["passed_cases"] == result["case_count"]
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--project-dir", required=True, type=Path)
    parser.add_argument("--tasks-file", type=Path, default=Path(__file__).with_name("tasks.json"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    registry = json.loads(args.tasks_file.read_text(encoding="utf-8"))
    task = next((item for item in registry["tasks"] if item["task_id"] == args.task_id), None)
    if task is None:
        parser.error(f"Unknown task id: {args.task_id}")

    result = run_task(task, args.project_dir)
    rendered = json.dumps(result, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if result["all_tests_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
