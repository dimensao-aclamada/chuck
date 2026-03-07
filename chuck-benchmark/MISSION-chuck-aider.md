# Mission

## Objective
Build a native Chuck → Aider integration so that Chuck's context snapshots are
automatically available to Aider sessions, eliminating manual `/read` steps and
enabling Aider to work efficiently on large or non-git codebases.

## Background
Chuck manages codebase context through three artifacts:
- `.chuck/state.json` — snapshot metadata and per-file change counts
- `.chuck/patch.md` — human-readable diff since last snap
- `.chuck/manifest.json` — full codebase snapshot

Aider is an AI pair-programming CLI. It tracks context via git diffs and a
repo map, but has no awareness of Chuck snapshots. The integration must bridge
these two systems without patching either tool's source.

## Approach
Two complementary components:

1. **`chuck-aider` launcher script** — a thin wrapper that starts an Aider
   session pre-loaded with Chuck context. Reads the Chuck artifacts and
   translates them into Aider startup flags and `/read` instructions.

2. **`.aider.conf.yml` generator** — a `chuck aider-init` subcommand that
   writes an Aider config file for the current project, pointing Aider at
   Chuck's patch and manifest as read-only context files.

## Requirements

### Launcher (`chuck-aider`)
- [ ] Detect whether `.chuck/state.json` exists; abort gracefully if not
- [ ] If `.chuck/patch.md` is non-empty, pass it to Aider as a read-only
      context file (`--read .chuck/patch.md`)
- [ ] If patch word count exceeds a configurable threshold (default: 2000),
      fall back to passing `--read .chuck/manifest.json` instead
- [ ] Forward all remaining CLI arguments verbatim to `aider`
- [ ] Print a one-line summary of what Chuck context was loaded before
      handing off to Aider
- [ ] Work without git (do not require the project to be a git repo)

### Config generator (`chuck aider-init`)
- [ ] Write `.aider.conf.yml` with:
  - `read: [.chuck/patch.md]` (or manifest if patch is absent)
  - `auto-commits: false` (avoid git dependency for non-git projects)
  - `gitignore: false` (Chuck projects may not use git)
- [ ] Append `.aider*` and `.chuck/` to `.gitignore` if the project is a
      git repo, otherwise skip silently
- [ ] Be idempotent: re-running overwrites the file with current values

### Context selection logic (shared)
- [ ] Parse `.chuck/state.json` to read `changed_count` and `snapped_at`
- [ ] Use patch when `changed_count <= PATCH_THRESHOLD` (default: 20 files)
- [ ] Use manifest when patch is absent, too large, or change count exceeds
      threshold
- [ ] Expose threshold as `CHUCK_AIDER_PATCH_THRESHOLD` env var

## Constraints
- Python 3.9+, standard library only for the launcher
- Do not monkey-patch or modify Aider internals
- Do not require Chuck's source to be importable (read files directly)
- The launcher must be a single self-contained script (`chuck_aider.py`)
- Config generator may live inside Chuck's existing CLI if Chuck has one,
  otherwise implement as a standalone script

## File Layout
```
chuck_aider.py          # launcher script (entry point: chuck-aider)
chuck_aider_init.py     # config generator (entry point: chuck-aider-init)
tests/
  test_context_selection.py   # unit tests for patch vs manifest logic
  test_launcher_flags.py      # verify Aider flags are built correctly
```

## Success Criteria
The following workflows must work end-to-end:

```bash
# Start an Aider session with Chuck context auto-loaded
chuck-aider --model claude-sonnet-4-6

# Generate Aider config for the current Chuck project
chuck-aider-init

# Aider picks up Chuck context from generated config on next run
aider --model claude-sonnet-4-6
```

After `chuck snap` updates `.chuck/patch.md`, re-running `chuck-aider` must
reflect the new patch without any manual steps.

## Out of Scope
- GUI or TUI
- Automatic `chuck snap` triggering from within Aider
- Support for Aider's `--watch` mode
- Integration with Aider's in-session `/read` command (startup-only)
- Multi-repo or monorepo configurations
