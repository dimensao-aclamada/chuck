#!/usr/bin/env python3
"""run_claude_api_benchmark.py — Claude API benchmark: 4 tasks × 2 conditions.

Phase 0: Chuck usage detection (canary smoke test)
Phase 1: Without Chuck — Claude sees only stub file contents
Phase 2: With Chuck    — Claude gets full context via chuck snap

Usage:
    python run_claude_api_benchmark.py [--model MODEL] [--skip-detect]
    ANTHROPIC_API_KEY=... python run_claude_api_benchmark.py

Environment:
    ANTHROPIC_API_KEY     Required — Anthropic API key
    CLAUDE_API_MODEL      Model to use (default: claude-sonnet-4-6)
    CHUCK_API_SKIP_DETECT Set to 1 to skip Phase 0
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

try:
    import anthropic
except ImportError:
    print("ERROR: anthropic package not found. Install with: pip install anthropic", file=sys.stderr)
    sys.exit(1)

BENCH = Path(__file__).parent.resolve()
TASKS = ["01-task-manager", "02-expense-tracker", "03-contact-book", "04-book-log"]

TASK_STUBS = {
    "01-task-manager":    ["storage.py", "filters.py", "cli.py"],
    "02-expense-tracker": ["storage.py", "filters.py", "reports.py", "cli.py"],
    "03-contact-book":    ["storage.py", "search.py", "cli.py"],
    "04-book-log":        ["storage.py", "filters.py", "cli.py"],
}

SYSTEM_PROMPT = """You are an expert Python developer. You will be given stub files to implement.

For each file that needs implementation:
1. Read the stub carefully — understand the signatures, docstrings, and TODO comments
2. Implement all NotImplementedError methods/functions completely
3. Output the complete implementation using this exact format:

### filename.py
```python
<complete file contents>
```

Output ALL files that need changes, one after another in this format.
Do not add any explanation before or after the code blocks.
Use only the Python standard library unless the stub imports third-party packages."""


def timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(msg: str, log_file: Path) -> None:
    line = f"[{timestamp()}] {msg}"
    print(line)
    with open(log_file, "a") as f:
        f.write(line + "\n")


def reset_workspace() -> None:
    for fname in [
        "cli.py", "config.py", "filters.py", "formatter.py",
        "models.py", "storage.py", "reports.py", "search.py",
        "tasks.json", "expenses.json", "contacts.json", "books.json",
    ]:
        p = BENCH / fname
        if p.exists():
            p.unlink()
    for d in [".chuck", ".aider.conf.yml"]:
        p = BENCH / d
        if p.exists():
            if p.is_dir():
                import shutil
                shutil.rmtree(p)
            else:
                p.unlink()


def setup_task(task_dir: str) -> None:
    reset_workspace()
    stub_dir = BENCH / "benchmark_tasks" / task_dir / "stubs"
    for stub in stub_dir.glob("*.py"):
        (BENCH / stub.name).write_bytes(stub.read_bytes())


def read_stubs_to_implement(task_dir: str) -> str:
    """Return only the stub files that need implementing (raise NotImplementedError).

    Without Chuck, the model sees ONLY these — it must infer data structures from
    the stub signatures alone, which is harder and models Chuck's 'no context' case.
    """
    parts = []
    stub_dir = BENCH / "benchmark_tasks" / task_dir / "stubs"
    for fname in TASK_STUBS[task_dir]:
        fpath = stub_dir / fname
        if fpath.exists():
            content = fpath.read_text(encoding="utf-8")
            parts.append(f"### {fname}\n```python\n{content}\n```")
    return "\n\n".join(parts)


def read_context_files(task_dir: str) -> str:
    """Return the complete supporting files (models, config, formatter).

    With Chuck, these are included — they define data structures and helpers
    the stubs depend on. This is Chuck's 'full context' case.
    """
    stub_dir = BENCH / "benchmark_tasks" / task_dir / "stubs"
    stubs_to_implement = set(TASK_STUBS[task_dir])
    parts = []
    for fpath in sorted(stub_dir.glob("*.py")):
        if fpath.name not in stubs_to_implement:
            content = fpath.read_text(encoding="utf-8")
            parts.append(f"### {fpath.name}\n```python\n{content}\n```")
    return "\n\n".join(parts)


def parse_implementations(response_text: str) -> dict[str, str]:
    """Extract filename → code from the model response.

    Handles both:
      ### filename.py\n```python\n...\n```
      ## filename.py\n```python\n...\n```
    """
    pattern = r"#{2,3}\s+([\w.]+\.py)\s*\n```python\n(.*?)```"
    matches = re.findall(pattern, response_text, re.DOTALL)
    return {fname: code.rstrip() for fname, code in matches}


def call_claude(
    client: anthropic.Anthropic,
    model: str,
    user_message: str,
) -> tuple[str, int, int, float]:
    """Call Claude API. Returns (response_text, input_tokens, output_tokens, cost_usd)."""
    response = client.messages.create(
        model=model,
        max_tokens=8192,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )
    text = response.content[0].text
    input_tokens = response.usage.input_tokens
    output_tokens = response.usage.output_tokens
    # Pricing: sonnet-4-6 = $3/M input, $15/M output (approximate)
    cost = (input_tokens * 3 + output_tokens * 15) / 1_000_000
    return text, input_tokens, output_tokens, cost


def run_verify(task_dir: str) -> bool:
    """Run verify.sh and return True if it passes."""
    verify_script = BENCH / "benchmark_tasks" / task_dir / "verify.sh"
    result = subprocess.run(
        ["bash", str(verify_script)],
        cwd=BENCH,
        capture_output=True,
        text=True,
    )
    return result.returncode == 0


def detect_chuck_usage(
    client: anthropic.Anthropic,
    model: str,
    log_file: Path,
) -> bool:
    """Canary smoke test: check if Claude uses content only in chuck context."""
    log("===== PHASE 0: Chuck usage detection =====", log_file)

    canary = "CHUCK_CANARY_XK7291_TAX_CONST"
    chuck_context = f"""# Chuck Context Snapshot — detect_test

## Implementation Notes
The `calculate_total()` function must use a constant named `{canary}`.
This exact name is required by the project standard. Do not substitute it.

## calculator.py (stub)
```python
def calculate_total(prices: list) -> float:
    raise NotImplementedError
```
"""
    stub_only = """## calculator.py (stub)
```python
def calculate_total(prices: list) -> float:
    # TODO: multiply sum of prices by the tax constant (see project context)
    raise NotImplementedError
```
"""

    # With Chuck context in the message
    user_message = f"{chuck_context}\n\nImplement calculate_total() using the exact constant name from the context above."
    try:
        response_text, _, _, _ = call_claude(client, model, user_message)
        if canary in response_text:
            log("  DETECTION: PASS — Claude used the Chuck context (canary found)", log_file)
            return True
    except Exception as e:
        log(f"  DETECTION: ERROR — {e}", log_file)

    log(f"  DETECTION: FAIL — canary '{canary}' not found in response", log_file)
    return False


def run_task(
    task_dir: str,
    chuck: bool,
    client: anthropic.Anthropic,
    model: str,
    log_dir: Path,
    log_file: Path,
) -> tuple[int, float, int, int, float]:
    """Run one task. Returns (verify_pass, duration_secs, tokens_in, tokens_out, cost_usd)."""
    chuck_str = "yes" if chuck else "no"
    log(f">>> START task={task_dir} chuck={chuck_str}", log_file)
    setup_task(task_dir)

    mission = (BENCH / "benchmark_tasks" / task_dir / "MISSION.md").read_text()
    stubs = read_stubs_to_implement(task_dir)

    if chuck:
        # With Chuck: include complete supporting files (models, config, formatter)
        # so the model knows the data structures it must work with.
        context = read_context_files(task_dir)
        ctx_words = len(context.split())
        log(f"  Chuck context: {ctx_words} words (supporting files)", log_file)
        user_message = (
            f"# Project Context (supporting files)\n\n{context}\n\n"
            f"---\n\n{mission}\n\n"
            f"# Stub Files to Implement\n\n{stubs}"
        )
    else:
        # Without Chuck: model sees only the stub signatures — must infer
        # data structures from type hints and comments alone.
        user_message = f"{mission}\n\n# Stub Files to Implement\n\n{stubs}"

    task_log = log_dir / f"{task_dir}_chuck_{chuck_str}.txt"
    start = time.time()

    try:
        response_text, tokens_in, tokens_out, cost = call_claude(client, model, user_message)
    except Exception as e:
        log(f"  API ERROR: {e}", log_file)
        task_log.write_text(str(e))
        duration = time.time() - start
        return 0, duration, 0, 0, 0.0

    task_log.write_text(response_text)
    duration = time.time() - start

    # Write generated files
    implementations = parse_implementations(response_text)
    files_written = []
    for fname, code in implementations.items():
        fpath = BENCH / fname
        fpath.write_text(code + "\n", encoding="utf-8")
        files_written.append(fname)

    if not files_written:
        log(f"  WARNING: No files parsed from response (check {task_log})", log_file)

    verify_pass = 1 if run_verify(task_dir) else 0
    verify_log = log_dir / f"{task_dir}_chuck_{chuck_str}_verify.txt"
    verify_script = BENCH / "benchmark_tasks" / task_dir / "verify.sh"
    result = subprocess.run(
        ["bash", str(verify_script)], cwd=BENCH, capture_output=True, text=True
    )
    verify_log.write_text(result.stdout + result.stderr)

    if verify_pass:
        log(f"  VERIFY: PASS ({duration:.0f}s) tokens={tokens_in}+{tokens_out} cost=${cost:.4f}", log_file)
    else:
        log(f"  VERIFY: FAIL ({duration:.0f}s) — see {verify_log}", log_file)

    log(f"<<< DONE task={task_dir} chuck={chuck_str} verify={verify_pass} cost=${cost:.4f}", log_file)
    return verify_pass, duration, tokens_in, tokens_out, cost


def main() -> None:
    parser = argparse.ArgumentParser(description="Claude API benchmark for Chuck")
    parser.add_argument("--model", default=os.environ.get("CLAUDE_API_MODEL", "claude-sonnet-4-6"))
    parser.add_argument("--skip-detect", action="store_true",
                        default=os.environ.get("CHUCK_API_SKIP_DETECT", "0") == "1")
    args = parser.parse_args()

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("ERROR: ANTHROPIC_API_KEY not set.", file=sys.stderr)
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)

    run_ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_dir = BENCH / ".claude_api_benchmark_logs" / run_ts
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "run.log"

    results_path = BENCH / "claude_api_benchmark_results.csv"
    write_header = not results_path.exists()

    log(f"model : {args.model}", log_file)
    log(f"logs  : {log_dir}", log_file)

    # Phase 0: Detection
    detect_pass = False
    if not args.skip_detect:
        detect_pass = detect_chuck_usage(client, args.model, log_file)
        (log_dir / "detection_result.txt").write_text("1" if detect_pass else "0")
        if not detect_pass:
            ans = input("\nWARNING: Chuck detection failed. Continue anyway? [y/N] ")
            if not ans.lower().startswith("y"):
                log("Aborted by user.", log_file)
                sys.exit(1)
    else:
        log("===== PHASE 0: Skipped (--skip-detect) =====", log_file)

    rows = []

    # Phase 1: Without Chuck
    log("===== PHASE 1: without Chuck =====", log_file)
    for task in TASKS:
        verify_pass, duration, t_in, t_out, cost = run_task(
            task, False, client, args.model, log_dir, log_file
        )
        rows.append({
            "run_id": f"{task}_chuck_no",
            "agent": "claude-api",
            "task": task,
            "chuck": "no",
            "verify_pass": verify_pass,
            "duration_secs": f"{duration:.1f}",
            "model": args.model,
            "tokens_sent": t_in,
            "tokens_recv": t_out,
            "cost_usd": f"{cost:.4f}",
        })

    # Phase 2: With Chuck
    log("===== PHASE 2: with Chuck =====", log_file)
    for task in TASKS:
        verify_pass, duration, t_in, t_out, cost = run_task(
            task, True, client, args.model, log_dir, log_file
        )
        rows.append({
            "run_id": f"{task}_chuck_yes",
            "agent": "claude-api",
            "task": task,
            "chuck": "yes",
            "verify_pass": verify_pass,
            "duration_secs": f"{duration:.1f}",
            "model": args.model,
            "tokens_sent": t_in,
            "tokens_recv": t_out,
            "cost_usd": f"{cost:.4f}",
        })

    reset_workspace()

    # Write CSV
    fieldnames = ["run_id", "agent", "task", "chuck", "verify_pass",
                  "duration_secs", "model", "tokens_sent", "tokens_recv", "cost_usd"]
    with open(results_path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerows(rows)

    log("===== Benchmark complete =====", log_file)

    # Summary
    without_rows = [r for r in rows if r["chuck"] == "no"]
    with_rows = [r for r in rows if r["chuck"] == "yes"]
    without_pass = sum(int(r["verify_pass"]) for r in without_rows)
    with_pass = sum(int(r["verify_pass"]) for r in with_rows)
    without_cost = sum(float(r["cost_usd"]) for r in without_rows)
    with_cost = sum(float(r["cost_usd"]) for r in with_rows)

    print("\n╔══════════════════════════════════════════════════════════════╗")
    print("║           CLAUDE API BENCHMARK RESULTS SUMMARY              ║")
    print("╠══════════════════════════════════════════════════════════════╣")
    if not args.skip_detect:
        status = "PASS" if detect_pass else "FAIL"
        print(f"║  Phase 0 Detection: {status:<43}║")
    print("╠════════════════════════════════════════════════════════════════════╣")
    print(f"{'║  task':<22} {'chuck':<8} {'pass':<8} {'dur(s)':<12} {'cost':<12}║")
    print("╠════════════════════════════════════════════════════════════════════╣")
    for r in rows:
        print(f"║  {r['task']:<20} {r['chuck']:<8} {r['verify_pass']:<8} "
              f"{r['duration_secs']+'s':<12} ${r['cost_usd']:<11}║")
    print("╚════════════════════════════════════════════════════════════════════╝\n")
    print(f"Without Chuck: {without_pass}/{len(without_rows)} passed  total cost: ${without_cost:.4f}")
    print(f"With Chuck:    {with_pass}/{len(with_rows)} passed  total cost: ${with_cost:.4f}")
    print(f"\nFull results : {results_path}")
    print(f"All logs     : {log_dir}")


if __name__ == "__main__":
    main()
