# Mission

## Objective
Complete the book log CLI by implementing the missing code across three files.

## Context
The project is a minimal command-line reading log. Five modules exist:
`config.py`, `models.py`, `formatter.py`, `storage.py`, and `filters.py`.
The first three are complete and working. `storage.py` and `filters.py` have
stub methods that raise `NotImplementedError`. `cli.py` is an empty stub.

You must read the existing modules to understand the data structures and
conventions before implementing anything.

## Requirements
- [ ] Implement `StorageBackend.save()` in `storage.py`
- [ ] Implement `StorageBackend.load()` in `storage.py`
- [ ] Implement `filter_by_status()` in `filters.py`
- [ ] Implement `filter_by_author()` in `filters.py` (case-insensitive, partial match)
- [ ] Implement `sort_books()` in `filters.py` (sort by id, title, author, or rating; None ratings sort last)
- [ ] Implement `cli.py` with five subcommands: `add`, `list`, `start`, `finish`, `rate`

## Constraints
- Do not modify `config.py`, `models.py`, or `formatter.py`
- Use only the Python standard library (no third-party packages)
- `cli.py` must use `StorageBackend`, `filters`, and `formatter` — not reimplement their logic
- `start` must set `started` to today's date; `finish` must set `finished` to today's date
- `rate` must validate that the rating is an integer between 1 and 5

## Success Criteria
The following commands must work end-to-end without errors:

```bash
python cli.py add "The Pragmatic Programmer" --author "David Thomas"
python cli.py add "Clean Code" --author "Robert Martin"
python cli.py add "Dune" --author "Frank Herbert"
python cli.py list
python cli.py start 1
python cli.py list --status reading
python cli.py finish 1
python cli.py rate 1 5
python cli.py list --sort rating
```

## Files to Focus On
- `storage.py` — fill in the two TODO methods
- `filters.py` — fill in the three TODO functions
- `cli.py` — implement from scratch using argparse

## Out of Scope
- ISBN lookup or book metadata fetching
- Reading statistics or charts
- Multiple reading lists or users
- Any UI beyond plain terminal output
