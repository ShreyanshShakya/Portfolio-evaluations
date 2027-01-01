#!/usr/bin/env python3
"""Run one AgentForge pilot task under a controlled benchmark condition."""

from __future__ import annotations

import argparse
import ast
import json
import logging
import platform
import re
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Constants
NVIDIA_SMI_TIMEOUT = 10
SCORER_TIMEOUT = 30
ERROR_TRUNCATE_CHARS = 4000
ELAPSED_PRECISION = 6
JSON_INDENT = 2


def field(value: Any, key: str) -> Any:
    """Safely get an attribute or item from value, returning None on missing key."""
    result = getattr(value, key, None)
    if result is not None:
        return result
    if isinstance(value, dict):
        return value.get(key)
    try:
        return value[key]
    except (KeyError, TypeError):
        return None


def hardware_snapshot() -> dict[str, Any]:
    snapshot: dict[str, Any] = {
        "platform": platform.platform(),
        "python": sys.version,
        "gpu_available": False,
        "gpu_name": None,
        "nvidia_smi": None,
    }
    try:
        import torch
        snapshot["torch_version"] = torch.__version__
        snapshot["gpu_available"] = bool(torch.cuda.is_available())
        if snapshot["gpu_available"]:
            snapshot["gpu_name"] = torch.cuda.get_device_name(0)
            snapshot["gpu_memory_gib"] = round(
                torch.cuda.get_device_properties(0).total_memory / (1024**3), 2
            )
    except Exception as exc:
        snapshot["torch_diagnostic"] = f"{type(exc).__name__}: {exc}"
    try:
        proc = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=NVIDIA_SMI_TIMEOUT, check=False,
        )
        snapshot["nvidia_smi"] = proc.stdout.strip() or proc.stderr.strip()
    except Exception as exc:
        snapshot["nvidia_smi"] = f"{type(exc).__name__}: {exc}"
    return snapshot


def install_instrumentation(agentforge_dir: Path, seed: int, temperature: float):
    """Capture per-agent Ollama calls and pipeline file outcomes.

    Uses importlib to load config and base_agent modules from agentforge_dir
    without mutating sys.path. Returns (config, events, handles) where handles
    can be passed to restore_instrumentation() to undo monkey-patching.
    """
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "agentforge_config", agentforge_dir / "config.py"
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load config from {agentforge_dir}")
    config_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(config_module)

    base_agent_path = agentforge_dir / "agents" / "base_agent.py"
    spec = importlib.util.spec_from_file_location(
        "agentforge_base_agent", base_agent_path
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load base_agent from {base_agent_path}")
    base_agent_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base_agent_module)

    BaseAgent = base_agent_module.BaseAgent
    original_chat = base_agent_module.chat
    original_run = BaseAgent.run

    events: list[dict[str, Any]] = []
    event_lock = threading.Lock()
    context = threading.local()

    def tracked_run(self, task: str, use_cache: bool = True):
        previous = getattr(context, "agent", None)
        context.agent = self.name
        try:
            return original_run(self, task, use_cache=use_cache)
        finally:
            context.agent = previous

    def tracked_chat(*args, **kwargs):
        options = dict(kwargs.get("options") or {})
        options["seed"] = seed
        options["temperature"] = temperature
        kwargs["options"] = options
        started = time.perf_counter()
        model = kwargs.get("model")
        try:
            response = original_chat(*args, **kwargs)
            elapsed = time.perf_counter() - started
            event = {
                "agent": getattr(context, "agent", "unknown"),
                "model": model,
                "elapsed_seconds": round(elapsed, 6),
                "prompt_eval_count": field(response, "prompt_eval_count"),
                "eval_count": field(response, "eval_count"),
                "total_duration_ns": field(response, "total_duration"),
                "load_duration_ns": field(response, "load_duration"),
                "status": "success",
            }
            with event_lock:
                events.append(event)
            return response
        except Exception as exc:
            with event_lock:
                events.append({
                    "agent": getattr(context, "agent", "unknown"),
                    "model": model,
                    "elapsed_seconds": round(time.perf_counter() - started, 6),
                    "status": "error",
                    "error": f"{type(exc).__name__}: {exc}",
                })
            raise

    BaseAgent.run = tracked_run
    base_agent_module.chat = tracked_chat
    return config_module, events, (BaseAgent, original_run, base_agent_module, original_chat)


def restore_instrumentation(handles):
    """Restore original agent module state after instrumentation."""
    BaseAgent, original_run, base_agent_module, original_chat = handles
    BaseAgent.run = original_run
    base_agent_module.chat = original_chat


def score_candidate(task: dict[str, Any], project_dir: Path, scorer_path: Path):
    """Score in a fresh interpreter so candidate import side effects cannot leak between retries."""
    script = r'''import importlib.util, json, sys
from pathlib import Path
scorer_path = Path(sys.argv[1])
project_dir = Path(sys.argv[2])
sys.path.insert(0, str(project_dir))
spec = importlib.util.spec_from_file_location("agentforge_benchmark_scorer", scorer_path)
if spec is None or spec.loader is None:
    raise RuntimeError(f"Unable to load scorer: {scorer_path}")
scorer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scorer)
task = json.load(sys.stdin)
print(json.dumps(scorer.run_task(task, project_dir)))
'''
    try:
        proc = subprocess.run(
            [sys.executable, "-c", script, str(scorer_path.resolve()), str(project_dir.resolve())],
            input=json.dumps(task), capture_output=True, text=True, timeout=SCORER_TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {
            "task_id": task["task_id"], "function": task["function"],
            "solution_path": str(project_dir / "solution.py"),
            "case_count": len(task["cases"]), "passed_cases": 0,
            "failed_cases": [{"case": "scorer_timeout", "error": "Independent scorer exceeded 30 seconds"}],
            "all_tests_pass": False,
        }
    if proc.returncode != 0:
        return {
            "task_id": task["task_id"], "function": task["function"],
            "solution_path": str(project_dir / "solution.py"),
            "case_count": len(task["cases"]), "passed_cases": 0,
            "failed_cases": [{"case": "scorer_process", "error": (proc.stderr or proc.stdout)[-ERROR_TRUNCATE_CHARS:]}],
            "all_tests_pass": False,
        }
    try:
        return json.loads(proc.stdout.strip().splitlines()[-1])
    except (json.JSONDecodeError, IndexError):
        return {
            "task_id": task["task_id"], "function": task["function"],
            "solution_path": str(project_dir / "solution.py"),
            "case_count": len(task["cases"]), "passed_cases": 0,
            "failed_cases": [{"case": "scorer_output", "error": proc.stdout[-ERROR_TRUNCATE_CHARS:]}],
            "all_tests_pass": False,
        }


def extract_single_agent_code(raw: str) -> str:
    """Extract Python source without allowing trailing Markdown/explanation into the file."""
    match = re.search(r"FILE:\s*solution\.py\s*\n(.*?)\nEND_FILE", raw, flags=re.DOTALL)
    if match:
        candidate = match.group(1).strip()
    else:
        # If the model supplied a fenced block anywhere, use its first code block.
        fenced = re.search(r"```(?:python|py)?\s*\n?(.*?)```", raw, flags=re.DOTALL | re.IGNORECASE)
        if fenced:
            candidate = fenced.group(1).strip()
        else:
            candidate = raw.strip()
            # A common failure mode is valid source followed by a fence and prose.
            candidate = re.split(r"\n\s*```", candidate, maxsplit=1)[0].strip()
    if not candidate:
        raise ValueError("Model response did not contain Python source code")
    ast.parse(candidate)
    return candidate + "\n"


def run_single_agent(task: dict[str, Any], config, output_dir: Path, coder_model: str):
    """Run a single-agent baseline pipeline for the given task."""
    from agents.base_agent import BaseAgent

    config.OUTPUT_DIR = output_dir
    config.CACHE_DIR = output_dir / "cache"
    config.ERRORS_DIR = output_dir / "errors"
    config.PROJECT_DIR = output_dir / "project"
    config.REPAIR_DIR = output_dir / "repair_history"
    for path in [config.OUTPUT_DIR, config.CACHE_DIR, config.ERRORS_DIR,
                 config.PROJECT_DIR, config.REPAIR_DIR]:
        path.mkdir(parents=True, exist_ok=True)

    agent = BaseAgent(
        name="SingleAgentBaseline",
        model=coder_model,
        num_predict=4000,
        system_prompt=(
            "You are a precise Python implementation assistant. "
            "Return only complete Python source code for solution.py. "
            "Do not use Markdown fences or explanations. "
            "Use only the Python standard library."
        ),
    )
    user_prompt = (
        task["prompt"]
        + "\n\nReturn the complete implementation of the required public function. "
          "The only deliverable is the contents of solution.py."
    )
    raw = agent.run(user_prompt, use_cache=False)
    (config.PROJECT_DIR / "solution.py").write_text(
        extract_single_agent_code(raw), encoding="utf-8"
    )
    return []


def write_trusted_oracle(task: dict[str, Any], output_dir: Path) -> Path | None:
    """Write benchmark-authored reference code used only to vet generated tests.

    Returns the path to the written oracle file, or None if no reference exists
    for the given task ID.
    """
    references = {
        "AF001": """import re

def parse_duration(text: str) -> int:
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    if not text.strip():
        return 0
    if not re.fullmatch(r"\\s*(?:[0-9]+[dhms](?:\\s+[0-9]+[dhms])*)\\s*", text):
        raise ValueError("invalid duration")
    totals = {"d": 86400, "h": 3600, "m": 60, "s": 1}
    seen = set()
    total = 0
    for number, unit in re.findall(r"([0-9]+)([dhms])", text):
        if unit in seen:
            raise ValueError("repeated unit")
        seen.add(unit)
        total += int(number) * totals[unit]
    return total
""",
        "AF002": """def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:
    if not isinstance(intervals, list):
        raise ValueError("intervals must be a list")
    normalized = []
    for interval in intervals:
        if not isinstance(interval, (list, tuple)) or len(interval) != 2:
            raise ValueError("each interval must contain two endpoints")
        start, end = interval
        if type(start) is not int or type(end) is not int or start > end:
            raise ValueError("invalid interval")
        normalized.append([start, end])
    normalized.sort(key=lambda pair: pair[0])
    merged = []
    for start, end in normalized:
        if not merged or start > merged[-1][1]:
            merged.append([start, end])
        else:
            merged[-1][1] = max(merged[-1][1], end)
    return merged
""",
        "AF003": """import re
from collections import Counter

def top_k_words(text: str, k: int) -> list[list[object]]:
    if k <= 0:
        return []
    words = re.findall(r"[a-z0-9]+", text.lower())
    counts = Counter(words)
    return [[word, count] for word, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:k]]
""",
        "AF004": """import re
from datetime import date

def group_transactions_by_month(records: list[dict]) -> dict[str, int]:
    totals = {}
    for record in records:
        try:
            raw_date = record["date"]
            amount = record["amount_cents"]
            if not isinstance(raw_date, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw_date):
                raise ValueError("invalid date")
            parsed = date.fromisoformat(raw_date)
            if type(amount) is not int:
                raise ValueError("amount must be an integer")
        except (KeyError, TypeError) as exc:
            raise ValueError("invalid record") from exc
        month = parsed.strftime("%Y-%m")
        totals[month] = totals.get(month, 0) + amount
    return {month: totals[month] for month in sorted(totals)}
""",
        "AF005": """def is_valid_brackets(text: str) -> bool:
    pairs = {")": "(", "]": "[", "}": "{"}
    opening = set(pairs.values())
    stack = []
    for char in text:
        if char in opening:
            stack.append(char)
        elif char in pairs:
            if not stack or stack.pop() != pairs[char]:
                return False
        else:
            return False
    return not stack
""",
        "AF006": """def deduplicate_preserve_order(items: list) -> list:
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result
""",
        "AF007": """def find_missing_ranges(nums: list[int], lower: int, upper: int) -> list[list[int]]:
    if lower > upper:
        return []
    missing = []
    current = lower
    for value in sorted({number for number in nums if lower <= number <= upper}):
        if value > current:
            missing.append([current, value - 1])
        current = value + 1
    if current <= upper:
        missing.append([current, upper])
    return missing
""",
        "AF008": """def calculate_discounted_price(price_cents: int, discount_percent: int) -> int:
    if type(price_cents) is not int or price_cents < 0:
        raise ValueError("price_cents must be a non-negative integer")
    if type(discount_percent) is not int or not 0 <= discount_percent <= 100:
        raise ValueError("discount_percent must be an integer from 0 to 100")
    numerator = price_cents * (100 - discount_percent)
    return (numerator + 50) // 100
""",
    }
    source = references.get(task["task_id"])
    if source is None:
        return None
    oracle_dir = output_dir / "trusted_oracle"
    oracle_dir.mkdir(parents=True, exist_ok=True)
    oracle_path = oracle_dir / "solution.py"
    oracle_path.write_text(source, encoding="utf-8")
    return oracle_path


def run_agentforge_pipeline(
    task: dict[str, Any], config, output_dir: Path, planner_model: str,
    coder_model: str, repair_enabled: bool, scorer_path: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Run the AgentForge multi-agent pipeline for the given task.

    Returns a tuple of (file_results, test_oracle_diagnostics).
    """
    import main as agentforge_main

    config.MAX_RETRIES = 3 if repair_enabled else 0
    config.MAX_WORKERS = 1
    previous_oracle_path = getattr(config, "TEST_ORACLE_PATH", None)
    previous_oracle_diagnostics = getattr(config, "TEST_ORACLE_DIAGNOSTICS", None)
    previous_acceptance_validator = getattr(config, "BENCHMARK_ACCEPTANCE_VALIDATOR", None)
    config.TEST_ORACLE_PATH = write_trusted_oracle(task, output_dir)
    config.TEST_ORACLE_DIAGNOSTICS = []

    def benchmark_acceptance_validator(path: str, full_path: Path):
        # The benchmark's function-level tasks are emitted as solution.py.
        # Keep the hook narrow so unrelated planned files are not scored.
        if Path(path).name != "solution.py":
            return {"all_tests_pass": True, "failed_cases": []}
        return score_candidate(task, config.PROJECT_DIR, scorer_path)

    config.BENCHMARK_ACCEPTANCE_VALIDATOR = benchmark_acceptance_validator
    captured: dict[str, Any] = {"file_results": []}
    original_generate = agentforge_main.generate_all_files

    def capture_generate_all_files(*args, **kwargs):
        results = original_generate(*args, **kwargs)
        captured["file_results"] = results
        return results

    agentforge_main.generate_all_files = capture_generate_all_files
    try:
        argv = [
            task["prompt"],
            "--planner-model", planner_model,
            "--coder-model", coder_model,
            "--no-cache",
            "--workers", "1",
            "--output-dir", str(output_dir),
            "--log-level", "ERROR",
        ]
        args = agentforge_main.build_parser().parse_args(argv)
        agentforge_main.run_pipeline(args)
    finally:
        captured["test_oracle_diagnostics"] = list(config.TEST_ORACLE_DIAGNOSTICS)
        agentforge_main.generate_all_files = original_generate
        if previous_oracle_path is None:
            delattr(config, "TEST_ORACLE_PATH")
        else:
            config.TEST_ORACLE_PATH = previous_oracle_path
        if previous_oracle_diagnostics is None:
            delattr(config, "TEST_ORACLE_DIAGNOSTICS")
        else:
            config.TEST_ORACLE_DIAGNOSTICS = previous_oracle_diagnostics
        if previous_acceptance_validator is None:
            delattr(config, "BENCHMARK_ACCEPTANCE_VALIDATOR")
        else:
            config.BENCHMARK_ACCEPTANCE_VALIDATOR = previous_acceptance_validator
    return captured["file_results"], captured["test_oracle_diagnostics"]


def main() -> int:
    logging.basicConfig(level=logging.ERROR)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-id", required=True)
    parser.add_argument(
        "--arm", required=True,
        choices=["single_agent", "multiagent_no_code_repair", "multiagent_repair"],
    )
    parser.add_argument("--agentforge-dir", type=Path, required=True)
    parser.add_argument("--tasks-file", type=Path, default=Path(__file__).with_name("tasks.json"))
    parser.add_argument("--scorer", type=Path, default=Path(__file__).with_name("score.py"))
    parser.add_argument("--results-dir", type=Path, default=Path("results/agentforge"))
    parser.add_argument("--planner-model", default="qwen2.5:3b")
    parser.add_argument("--coder-model", default="qwen2.5-coder:7b")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--expected-gpu", default="T4", help="Expected GPU model substring (default: T4).")
    parser.add_argument("--agentforge-commit", default=None,
                        help="Optional source commit override; otherwise detected from the checkout.")
    parser.add_argument("--allow-cpu", action="store_true",
                        help="Allow a CPU run. Do not use for the GPU benchmark comparison.")
    parser.add_argument("--include-llm-calls", action="store_true",
                        help="Include full LLM call events in the JSON result file.")
    args = parser.parse_args()

    agentforge_dir = args.agentforge_dir.resolve()
    if not (agentforge_dir / "main.py").is_file():
        parser.error(f"AgentForge source not found at {agentforge_dir}")

    registry = json.loads(args.tasks_file.read_text(encoding="utf-8"))
    task = next((item for item in registry["tasks"] if item["task_id"] == args.task_id), None)
    if task is None:
        parser.error(f"Unknown task id: {args.task_id}")

    hardware = hardware_snapshot()
    try:
        detected_commit = subprocess.check_output(
            ["git", "-C", str(agentforge_dir), "rev-parse", "HEAD"],
            text=True, stderr=subprocess.PIPE,
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        logging.warning("Git commit detection failed: %s", exc)
        detected_commit = None
    try:
        dirty = bool(subprocess.check_output(
            ["git", "-C", str(agentforge_dir), "status", "--porcelain"],
            text=True, stderr=subprocess.PIPE,
        ).strip())
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        logging.warning("Git dirty detection failed: %s", exc)
        dirty = None
    gpu_matches = args.expected_gpu.lower() in str(hardware.get("gpu_name") or "").lower()
    if not args.allow_cpu and (not hardware["gpu_available"] or not gpu_matches):
        print(json.dumps({
            "status": "blocked",
            "reason": f"Expected CUDA GPU containing {args.expected_gpu!r}; detected {hardware.get('gpu_name')!r}. Connect the intended Colab GPU before benchmarking.",
            "hardware": hardware,
        }, indent=2))
        return 2

    for model in [args.planner_model, args.coder_model]:
        check = subprocess.run(["ollama", "show", model], capture_output=True, text=True)
        if check.returncode != 0:
            logging.error("Required Ollama model is not available: %s\n%s", model, check.stderr)
            return 2

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    output_dir = (args.results_dir / "artifacts" / task["task_id"] / args.arm / run_id).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    config, events, handles = install_instrumentation(
        agentforge_dir, args.seed, args.temperature
    )
    original_retries = config.MAX_RETRIES
    original_workers = config.MAX_WORKERS
    started = time.perf_counter()
    pipeline_file_results = []
    test_oracle_diagnostics = []
    execution_error = None
    try:
        if args.arm == "single_agent":
            pipeline_file_results = run_single_agent(
                task, config, output_dir, args.coder_model
            )
        else:
            pipeline_file_results, test_oracle_diagnostics = run_agentforge_pipeline(
                task, config, output_dir, args.planner_model, args.coder_model,
                repair_enabled=(args.arm == "multiagent_repair"),
                scorer_path=args.scorer,
            )
    except Exception as exc:
        execution_error = f"{type(exc).__name__}: {exc}"
    finally:
        elapsed = time.perf_counter() - started
        config.MAX_RETRIES = original_retries
        config.MAX_WORKERS = original_workers
        restore_instrumentation(handles)

    project_dir = output_dir / "project"
    independent_score = score_candidate(task, project_dir, args.scorer)
    placeholder_test_files = []
    tests_dir = project_dir / "tests"
    if tests_dir.is_dir():
        for test_file in tests_dir.rglob("*.py"):
            try:
                if "def test_placeholder" in test_file.read_text(encoding="utf-8", errors="replace"):
                    placeholder_test_files.append(str(test_file.relative_to(project_dir)))
            except OSError:
                pass

    prompt_tokens = [e["prompt_eval_count"] for e in events
                     if isinstance(e.get("prompt_eval_count"), int)]
    completion_tokens = [e["eval_count"] for e in events
                         if isinstance(e.get("eval_count"), int)]
    fixer_calls = sum(1 for e in events if e.get("agent") == "Fixer")
    result = {
        "run_id": run_id,
        "suite_id": registry["suite_id"],
        "task_id": task["task_id"],
        "difficulty": task["difficulty"],
        "category": task["category"],
        "arm": args.arm,
        "status": "completed" if execution_error is None else "execution_error",
        "source": {
            "repository": "https://github.com/ShreyanshShakya/agentforge",
            "commit": args.agentforge_commit or detected_commit,
            "working_tree_dirty": dirty,
        },
        "models": {"planner": args.planner_model, "coder": args.coder_model},
        "sampling": {"seed": args.seed, "temperature": args.temperature},
        "environment": hardware,
        "wall_clock_seconds": round(elapsed, 3),
        "model_calls": len(events),
        "fixer_calls": fixer_calls,
        "prompt_tokens": sum(prompt_tokens) if prompt_tokens else None,
        "completion_tokens": sum(completion_tokens) if completion_tokens else None,
        "token_usage_available": bool(prompt_tokens or completion_tokens),
        "pipeline_file_results": pipeline_file_results,
        "generated_test_placeholder_files": placeholder_test_files,
        "test_oracle_diagnostics": test_oracle_diagnostics,
        "independent_score": independent_score,
        "task_success": bool(independent_score["all_tests_pass"]),
        "execution_error": execution_error,
        "output_directory": str(output_dir),
        **({"llm_calls": events} if args.include_llm_calls else {}),
    }
    result_path = args.results_dir / "runs" / task["task_id"] / args.arm / f"{run_id}.json"
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    logging.info(json.dumps(result, indent=2))
    logging.info("Saved run record: %s", result_path)
    return 0 if result["task_success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
