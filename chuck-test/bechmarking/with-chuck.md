# Mission Report

## Status
SUCCESS

## Summary
Implemented the three missing modules (`storage.py`, `filters.py`, `cli.py`) to complete a minimal command-line task manager. All six end-to-end commands from the success criteria run without errors.

## Changes Made
- **`storage.py`** — Implemented `StorageBackend.save()` (serializes task list to JSON) and `StorageBackend.load()` (deserializes from JSON; returns empty list if file is absent).
- **`filters.py`** — Implemented `filter_by_status()`, `filter_by_project()`, and `sort_tasks()`. For `sort_tasks`, the "due" key uses a tuple sort key `(due is None, due)` so tasks without a due date naturally sort last.
- **`cli.py`** — Implemented from scratch using `argparse` with three subcommands: `add`, `list`, and `done`. Each subcommand delegates entirely to `StorageBackend`, `filters`, and `formatter`; no logic is re-implemented in the CLI layer.
- **`README.md`** — Updated to reflect completed status and added per-command usage sections.

## Challenges Encountered
No significant challenges. The existing modules (`models.py`, `config.py`, `formatter.py`) provided clean interfaces that made implementation straightforward. The `Task.to_dict()` / `Task.from_dict()` methods handled all serialization edge cases (e.g., optional `due` date).

## Decisions Made
- **Sort key for "due"**: Used `(t.due is None, t.due)` so `None` values sort after all real dates without a sentinel value or special-case branch.
- **`done` error handling**: Prints to stderr and exits with code 1 if the task ID is not found, which is standard CLI behavior.
- **Default project**: Delegated to `config.DEFAULT_PROJECT` ("inbox") rather than hard-coding a string in `cli.py`.

## Testing Done
Ran all six commands from the success criteria in sequence against a fresh `tasks.json`:
```
python cli.py add "Buy milk" --project home
python cli.py add "Write report" --project work --due 2026-03-10
python cli.py list
python cli.py list --project work --status todo --sort due
python cli.py done 1
python cli.py list
```
All produced correct output including proper status icons, formatting, filtering, and sorting.

## Known Issues
None.

## Improvement Opportunities
- `cli.py` could validate the `--due` date format and print a user-friendly error instead of a raw `ValueError` from `date.fromisoformat`.
- `filter_by_status` accepts any string; it could validate against `config.STATUSES`.

## Ideas for Future
- `edit` subcommand to update title, project, due, or notes on an existing task.
- `delete` subcommand to remove a task.
- `--all` flag on `list` to show both todo and done tasks (current default shows all, but explicit filtering is cleaner).
- Multiple-project support (comma-separated or repeated `--project` flags).

## Mission Feedback
The MISSION.md was clear and well-structured. Having the success-criteria commands listed explicitly made it easy to verify completeness. One minor addition that would help: specifying the expected output format so the formatter's role is unambiguous for a reader who hasn't yet read `formatter.py`.

---
*Session Hash: 268bf2f8-d22b-46e7-822a-99b3fb709fbd*
*Completed: 2026-03-02 21:45*
*Tokens: input 23 / output 4,709 / cache-write 34,397 / cache-read 508,474*
