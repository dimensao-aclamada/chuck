# Aider × Chuck Benchmark

Compares Aider's performance on four coding tasks **with and without Chuck context**.

## Prerequisites

```bash
pip install aider-chat          # Aider AI coding assistant
pip install -e /path/to/chuck  # Chuck context tool
```

Verify both are available:
```bash
aider --version
chuck --version
```

## Quick Start

```bash
# Full benchmark (detection + 4 tasks × 2 conditions)
bash run_aider_benchmark.sh

# Use a specific model
bash run_aider_benchmark.sh --model claude-opus-4-6

# Skip Phase 0 detection test (if you already know aider reads --read files)
bash run_aider_benchmark.sh --skip-detect
CHUCK_AIDER_SKIP_DETECT=1 bash run_aider_benchmark.sh
```

## How It Works

### Phase 0 — Chuck Usage Detection

Before the main benchmark, a canary smoke test checks whether Aider actually
reads and uses files passed via `--read`:

1. Creates a temp project with a unique canary constant name **only** in
   `.chuck/snap_context.md` (not in any editable file)
2. Asks Aider to implement a function using the constant from the context
3. **PASS**: canary appears in the generated code → Aider reads `--read` files
4. **FAIL**: canary absent → Aider ignores `--read` context; results between
   conditions will likely be identical

Run the detection test standalone:
```bash
bash detect_chuck_usage.sh [--model MODEL]
```

### Phase 1 — Without Chuck (baseline)

Aider sees **only the stub files** it's asked to edit:
```bash
aider --yes --no-git --no-auto-commits --model $MODEL \
  --message "$(cat MISSION.md)" \
  storage.py filters.py cli.py
```

Aider must discover the project structure (models, config, formatter) by
reading the stubs, which only contain `TODO` comments and partial signatures.

### Phase 2 — With Chuck

1. `chuck init .` — initialize Chuck in the workspace
2. `chuck snap > .chuck/snap_context.md` — capture **all** project files
   (including the complete `models.py`, `formatter.py`, `config.py`) as a
   structured markdown document
3. Aider pre-loads this full-project context:

```bash
aider --yes --no-git --no-auto-commits --model $MODEL \
  --read .chuck/snap_context.md \
  --message "$(cat MISSION.md)" \
  storage.py filters.py cli.py
```

The Chuck context gives Aider a complete picture of the project's data
structures, function signatures, and conventions **before** it starts coding.

## Benchmark Tasks

| # | Task | Stubs to implement | Key challenge |
|---|------|--------------------|---------------|
| 01 | Task Manager CLI | `storage.py`, `filters.py`, `cli.py` | `None` due dates sort last |
| 02 | Expense Tracker | `storage.py`, `filters.py`, `reports.py`, `cli.py` | dollars→cents; inclusive date range |
| 03 | Contact Book | `storage.py`, `search.py`, `cli.py` | case-insensitive partial match; tag dedup |
| 04 | Book Log | `storage.py`, `filters.py`, `cli.py` | `None` rating sorts last; auto dates |

Each task is scored by running `benchmark_tasks/<task>/verify.sh`: all
commands must exit 0.

## Results

Results are appended to `aider_benchmark_results.csv`:

| Column | Description |
|--------|-------------|
| `run_id` | `<task>_chuck_<yes\|no>` |
| `task` | task directory name |
| `chuck` | `yes` or `no` |
| `verify_pass` | `1` = all verify commands passed, `0` = failed |
| `duration_secs` | wall-clock seconds for the Aider run |
| `model` | Aider model used |

Logs (full Aider conversation + verify output) are in
`.aider_benchmark_logs/<timestamp>/`.

## Interpreting Results

- `verify_pass` is the primary metric: did Aider produce correct, working code?
- Compare `chuck=no` vs `chuck=yes` pass rates across all 4 tasks
- If detection PASS + Chuck improves pass rate → Chuck context adds value
- If detection FAIL → integration is broken; fix `--read` before concluding

## Relationship to Goose Benchmark

| | Goose (`run_benchmark.sh`) | Aider (`run_aider_benchmark.sh`) |
|-|---------------------------|----------------------------------|
| Agent | Goose via `st8 mission` | Aider via `--message` |
| Chuck integration | `chuck integrate goose` | `chuck snap > .chuck/snap_context.md` |
| Output scored | Mission reports (LLM judge) | `verify.sh` pass/fail |
| Score tool | `score_reports.py` | verify exit code |
