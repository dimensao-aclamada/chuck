# Mission

## Objective
Complete the expense tracker CLI by implementing the missing code across four files.

## Context
The project is a minimal command-line expense tracker. Six modules exist:
`config.py`, `models.py`, `formatter.py`, `storage.py`, `filters.py`, and `reports.py`.
The first three are complete and working. `storage.py`, `filters.py`, and `reports.py`
have stub methods that raise `NotImplementedError`. `cli.py` is an empty stub.

You must read the existing modules to understand the data structures and
conventions before implementing anything.

## Requirements
- [ ] Implement `StorageBackend.save()` in `storage.py`
- [ ] Implement `StorageBackend.load()` in `storage.py`
- [ ] Implement `filter_by_category()` in `filters.py`
- [ ] Implement `filter_by_date_range()` in `filters.py` (inclusive on both ends)
- [ ] Implement `sort_expenses()` in `filters.py` (sort by id, date, amount, or category)
- [ ] Implement `total_by_category()` in `reports.py`
- [ ] Implement `grand_total()` in `reports.py`
- [ ] Implement `cli.py` with three subcommands: `add`, `list`, `summary`

## Constraints
- Do not modify `config.py`, `models.py`, or `formatter.py`
- Use only the Python standard library (no third-party packages)
- `cli.py` must use `StorageBackend`, `filters`, `reports`, and `formatter` — not reimplement their logic

## Success Criteria
The following commands must work end-to-end without errors:

```bash
python cli.py add 12.50 --category food --desc "lunch"
python cli.py add 45.00 --category transport --desc "taxi to airport"
python cli.py add 8.99 --category food --desc "coffee and snack"
python cli.py list
python cli.py list --category food --sort amount
python cli.py summary
```

## Files to Focus On
- `storage.py` — fill in the two TODO methods
- `filters.py` — fill in the three TODO functions
- `reports.py` — fill in the two TODO functions
- `cli.py` — implement from scratch using argparse

## Out of Scope
- Currency conversion or multi-currency support
- CSV import/export
- Authentication or multi-user support
- Any UI beyond plain terminal output
