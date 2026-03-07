# Benchmark Task Suite

Four self-contained tasks for comparing Goose with and without Chuck.

Each task follows the same structure:
- **complete modules** (`config.py`, `models.py`, `formatter.py`) — given to the agent as working context
- **stub modules** — partially or fully unimplemented, raise `NotImplementedError`
- **`cli.py`** — empty stub, must be implemented from scratch
- **`MISSION.md`** — task specification for the agent
- **`verify.sh`** — runs the success-criteria commands to check correctness

## Tasks

| # | Name | Stubs | Key hidden challenge |
|---|------|-------|----------------------|
| 01 | Task Manager CLI | `storage.py`, `filters.py`, `cli.py` | `None` due dates sort last |
| 02 | Expense Tracker | `storage.py`, `filters.py`, `reports.py`, `cli.py` | dollars→cents conversion; inclusive date range |
| 03 | Contact Book | `storage.py`, `search.py`, `cli.py` | case-insensitive partial match; tag deduplication |
| 04 | Book Log | `storage.py`, `filters.py`, `cli.py` | `None` rating sorts last; auto-set started/finished dates |

## Running a task

1. Copy all files from `benchmark_tasks/NN-task-name/stubs/` to the project root
2. Remove any leftover data file (`*.json`) from a previous run
3. Hand the agent `MISSION.md` and let it run
4. After the agent finishes, run `verify.sh` to check correctness
5. Tag the resulting `REPORT_*.md` with `chuck_active: true/false` in its frontmatter

## Resetting between runs

The `stubs/` directory is the canonical starting state.
Copy it fresh to the project root before each run to ensure a clean slate.
