# Mission

## Objective
Complete the task manager CLI by implementing the missing code across three files.

## Context
The project is a minimal command-line task manager. Five modules exist:
`config.py`, `models.py`, `formatter.py`, `storage.py`, and `filters.py`.
The first three are complete and working. `storage.py` and `filters.py` have
stub methods that raise `NotImplementedError`. `cli.py` is an empty stub.

You must read the existing modules to understand the data structures and
conventions before implementing anything.

## Requirements
- [ ] Implement `StorageBackend.save()` in `storage.py`
- [ ] Implement `StorageBackend.load()` in `storage.py`
- [ ] Implement `filter_by_status()` in `filters.py`
- [ ] Implement `filter_by_project()` in `filters.py`
- [ ] Implement `sort_tasks()` in `filters.py` (sort by id, due, or project; None due dates sort last)
- [ ] Implement `cli.py` with three argparse subcommands: `add`, `list`, `done`

## Constraints
- Do not modify `config.py`, `models.py`, or `formatter.py`
- Use only the Python standard library (no third-party packages)
- `cli.py` must use `StorageBackend`, `filters`, and `formatter` — not reimplement their logic

## Success Criteria
The following commands must work end-to-end without errors:

```bash
python cli.py add "Buy milk" --project home
python cli.py add "Write report" --project work --due 2026-03-10
python cli.py list
python cli.py list --project work --status todo --sort due
python cli.py done 1
python cli.py list
```

## Files to Focus On
- `storage.py` — fill in the two TODO methods
- `filters.py` — fill in the three TODO functions
- `cli.py` — implement from scratch using argparse

## Out of Scope
- Unit tests
- Config file or environment variable support
- Any UI beyond plain terminal output
