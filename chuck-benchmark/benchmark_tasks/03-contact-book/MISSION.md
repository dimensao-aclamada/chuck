# Mission

## Objective
Complete the contact book CLI by implementing the missing code across three files.

## Context
The project is a minimal command-line contact book. Five modules exist:
`config.py`, `models.py`, `formatter.py`, `storage.py`, and `search.py`.
The first three are complete and working. `storage.py` and `search.py` have
stub methods that raise `NotImplementedError`. `cli.py` is an empty stub.

You must read the existing modules to understand the data structures and
conventions before implementing anything.

## Requirements
- [ ] Implement `StorageBackend.save()` in `storage.py`
- [ ] Implement `StorageBackend.load()` in `storage.py`
- [ ] Implement `search_by_name()` in `search.py` (case-insensitive, partial match)
- [ ] Implement `search_by_tag()` in `search.py` (case-insensitive exact match on tag)
- [ ] Implement `search_any()` in `search.py` (matches name, email, or any tag; no duplicate results)
- [ ] Implement `cli.py` with five subcommands: `add`, `list`, `search`, `tag`, `delete`

## Constraints
- Do not modify `config.py`, `models.py`, or `formatter.py`
- Use only the Python standard library (no third-party packages)
- `cli.py` must use `StorageBackend`, `search`, and `formatter` — not reimplement their logic
- `tag` subcommand must not add duplicate tags to a contact

## Success Criteria
The following commands must work end-to-end without errors:

```bash
python cli.py add "Alice Smith" --email alice@example.com --tags work,friend
python cli.py add "Bob Jones" --email bob@example.com --tags work
python cli.py add "Carol Wu" --phone "555-9876"
python cli.py list
python cli.py search alice
python cli.py search --tag work
python cli.py tag 3 friend
python cli.py delete 2
python cli.py list
```

## Files to Focus On
- `storage.py` — fill in the two TODO methods
- `search.py` — fill in the three TODO functions
- `cli.py` — implement from scratch using argparse

## Out of Scope
- Phone number validation or normalization
- Duplicate contact detection
- Import/export to vCard or CSV
- Any UI beyond plain terminal output
