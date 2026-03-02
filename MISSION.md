# Chuck — Mission & Design Decisions

This document captures the product direction and design decisions for Chuck's next evolution.

---

## What Chuck Is

A standalone Python library and CLI that sits between raw project files and any consumer (LLMs, agents, pipelines, humans). It ingests files, tracks changes, and produces clean, token-aware context digests.

Chuck is not a framework. No daemon, no server, no background process. Think of it like `.gitignore` — a simple standard anyone can adopt.

---

## Core Workflow

The central mental model is a two-speed system:

- **`snap`** — full baseline. Saves the current state and emits full context to stdout. Use after significant changes (big refactors, feature merges, first run).
- **`patch`** — partial delta. Emits only what changed since the last snap, without moving the baseline. Use for small iterative changes before prompting a model.

```bash
# First time — model gets the full picture
chuck snap | claude "review this codebase"

# Small changes — model gets only the delta
chuck patch | claude "fix the bug in auth.py"

# Silent snap for git hooks / CI
chuck snap --quiet
```

The user almost always calls `patch`. They only reach for `snap` when they know something significant happened.

---

## Key Design Decisions

### 1. One instance per directory — the git model

There are no named contexts. The **directory is the context**. Each directory that needs tracking gets its own `chuck init`, producing its own `.chuck/` folder.

For a monorepo:
```
my-app/           ← chuck init (tracks README, root config, etc.)
my-app/backend/   ← chuck init (tracks backend only)
my-app/frontend/  ← chuck init (tracks frontend only)
```

All commands take an optional path argument that selects which instance to operate on. It defaults to the current directory.

```bash
chuck snap /frontend      # significant change on frontend
chuck patch /backend      # small change on backend
chuck patch               # small change at root (README, etc.)
```

The root instance's `.chuckignore` lists `/frontend/` and `/backend/` to avoid overlap:
```gitignore
/frontend/
/backend/
```

Each instance tracks everything in its directory minus its own `.chuckignore`. No patterns to configure, no names to invent — just ignore what you don't want. Same mental model as git.

This replaces the previous named-context system (`chuck add <name> <paths>`). The `chuck add` command is removed.

### 2. Ignore-based tracking — no include patterns

Chuck tracks **everything in its directory** by default. There are no include patterns to configure. Exclusions are handled exclusively via `.chuckignore`, using the same gitignore syntax developers already know.

```bash
chuck init          # tracks everything here, no patterns needed
```

```gitignore
# .chuckignore — same syntax as .gitignore
dist/
*.log
secrets.env
```

This is the git mental model: the default is "track all", and you opt out. It removes the upfront design burden of deciding what to include.

### 3. No event listener / file watcher

Event listeners and filesystem watchers go against Chuck's "no daemon" philosophy. They add complexity, dependencies, and lifecycle management.

The right solution for automated updates is **git hooks** — a `post-commit` or `post-push` hook that calls `chuck patch`. This is reliable, standard, and requires no background process.

### 4. `digest` is deprecated — `snap` outputs to stdout

`digest` was a separate command to emit the latest snapshot content. It is removed. `snap` now does both: saves the baseline and emits full context to stdout.

Use `--quiet` to suppress output when output is not needed (git hooks, CI):

```bash
chuck snap          # save + emit full context to stdout
chuck snap --quiet  # save only, no output
```

`patch` already emits its output to stdout. No change there.

### 5. `patch` replaces `diff-digest`

`diff-digest` is accurate but not intuitive. `patch` is immediately understood: small change, partial update.

`sync` was considered and rejected — it's ambiguous between "partial sync" and "full sync". `patch` has no such ambiguity.

### 6. `patch` does not advance the baseline

`patch` reads the last snap, computes the current delta, and outputs it — without saving anything. The snap stays as the stable reference point the model already knows.

This means every `patch` call answers: *"here's what changed from what you already know."*

### 7. Auto-snap threshold

If the diff grows beyond a configurable threshold, `patch` automatically promotes to `snap` before outputting. The user never has to think about it.

```json
// .chuck/config.json
{
  "settings": {
    "auto_snap_threshold": {
      "files": 10,
      "tokens": 2000
    }
  }
}
```

When auto-promoted, Chuck notifies the user:
```
auto-snapped: diff exceeded 2000 tokens. new baseline set.
```

### 8. Always-current state and patch files

Chuck maintains two always-current files, updated on every `snap` or `patch`:

**`.chuck/state.json`** — lightweight machine-readable state:
```json
{
  "last_snap": "2026-03-02T10:00:00Z",
  "files": 42,
  "tokens": 8432,
  "changes_since_snap": {
    "files": 3,
    "tokens_delta": 210
  },
  "paths": {
    "snap": ".chuck/manifest.json",
    "patch": ".chuck/patch.md"
  }
}
```

**`.chuck/patch.md`** — always-current delta content. Agent models read this on demand instead of receiving it in every prompt.

### 9. Two output modes

**Stdout (non-agent models)** — default. Content piped directly into prompts.

```bash
chuck patch | llm "fix the auth bug"
chuck snap  | llm "review this codebase"
```

**Files on disk (agent models)** — agent reads files via tool calls on demand. Chuck writes the state and patch files; the agent decides what to fetch.

```bash
chuck patch --quiet  # writes .chuck/patch.md, no stdout
chuck snap --quiet   # writes .chuck/manifest.json, no stdout
```

### 10. Agent integrations via `chuck integrate`

Chuck generates thin integration glue per agent on request. Chuck owns `.chuck/` — it does not write into `.claude/` or other agent-specific directories. Integration files are generated output, not Chuck's data.

```bash
chuck integrate claude   # appends a Chuck section to CLAUDE.md at project root
chuck integrate goose    # writes Goose-compatible context instructions
chuck integrate agents   # writes AGENTS.md at project root (generic)
```

The generated content tells the agent where Chuck's state and patch files are and how to use them. Example generated CLAUDE.md section:

```markdown
## Chuck Context

This project uses Chuck for context management.

- State: `.chuck/state.json` — snapshot metadata and change counts
- Patch: `.chuck/patch.md` — what changed since last snap
- Full context: `.chuck/manifest.json` — complete snapshot

On each message, check the patch first. Read the full context only if the
patch is too large to reason about, or if you have no prior context.
```

---

## CLI Commands

| Command | Description |
|---------|-------------|
| `chuck init [path]` | Initialize `.chuck/` in a directory |
| `chuck snap [path]` | Full baseline snapshot — saves and emits to stdout |
| `chuck patch [path]` | Delta since last snap — emits to stdout, baseline unchanged |
| `chuck diff [path]` | Show change summary (files/tokens) without emitting content |
| `chuck status [path]` | Show metadata |
| `chuck ls [path]` | List all Chuck instances found under a path |
| `chuck reset [path]` | Clear snapshot history |
| `chuck integrate <agent> [path]` | Generate agent-specific integration files |

**Removed:** `chuck digest`, `chuck diff-digest`, `chuck add`

All `[path]` arguments default to the current directory.

**Common flags:**
- `--quiet` — suppress stdout output (for git hooks, CI)
- `--format markdown|xml|json` — output format (default: markdown)
- `--budget <tokens>` — token budget for chunked output

---

## File Layout

No `contexts/` subdirectory — one instance per directory, flat layout.

```
.chuck/
├── config.json        # Settings (auto_snap_threshold, etc.)
├── state.json         # Always-current lightweight state (auto-updated)
├── patch.md           # Always-current delta content (auto-updated)
├── manifest.json      # Latest full snapshot
└── snapshots/
    ├── 2026-03-02T10-00-00Z.json
    └── ...
```

---

## Monorepo Layout Example

```
my-app/
├── .chuck/            ← tracks root files (README, config, etc.)
├── .chuckignore       ← contains /frontend/ and /backend/
├── README.md
├── backend/
│   ├── .chuck/        ← tracks backend only
│   └── .chuckignore
└── frontend/
    ├── .chuck/        ← tracks frontend only
    └── .chuckignore
```

---

## What Chuck Is Not Building

- **Named contexts** — the directory is the context (git model)
- **Event listeners / file watchers** — use git hooks instead
- **A daemon or background process** — Chuck is always on-demand
- **IDE plugins** — Chuck is a standard; IDEs can integrate it, Chuck doesn't integrate them
- **LLM-specific features** — Chuck is and remains agent-agnostic
