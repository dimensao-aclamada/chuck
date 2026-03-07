## Chuck Context

This project uses Chuck for context management.

- State: `..chuck/state.json` — snapshot metadata and change counts
- Patch: `..chuck/patch.md` — what changed since last snap
- Full context: `..chuck/manifest.json` — complete snapshot

On each message, check the patch first. Read the full context only if the
patch is too large to reason about, or if you have no prior context.
