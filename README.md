# Chuck

**Give any agent or human the right context at the right time, and know when that context has changed.**

Chuck is a standalone Python library and CLI that sits between raw project files and whatever consumes them — LLMs, agents, pipelines, humans. It ingests files, tracks changes, and produces clean, token-aware context digests in markdown, XML, or JSON.

Chuck is not a framework. Chuck is not tied to any LLM or IDE. Think of it like `.gitignore` — a simple standard anyone can adopt.

```bash
pip install chuck

chuck init
chuck add src "src/**/*.py"
chuck snap src
chuck digest src | claude "review this code for security issues"
```

---

## Why Chuck

Every AI-assisted workflow has the same bottleneck: context. Agents need to know what files exist, what changed, what matters, and how much fits in their window. Every tool solves this differently. Chuck is the standard.

- **Agnostic.** No dependency on Claude, GPT, Ollama, Cursor, or any specific tool.
- **Standalone.** `pip install chuck`. No daemon, no server, no background process.
- **Persistent by convention.** State lives in `.chuck/` at the project root. Delete it and Chuck starts fresh. Commit it and your team shares context state.
- **Honest about limits.** Chuck counts tokens, chunks when content exceeds a budget, and tells you what it excluded and why.

---

## Install

```bash
pip install chuck
```

Python 3.9+ required. No required dependencies — tiktoken is optional (falls back to a word-based estimator).

```bash
pip install "chuck[tiktoken]"  # For accurate token counting with cl100k_base
```

---

## Concepts

| Concept | Description |
|---------|-------------|
| **Context** | A named collection of files Chuck tracks. Defined by glob patterns. |
| **Snapshot** | A point-in-time record of a context's file hashes and metadata. |
| **Chunk** | A section of content sized to fit within a token budget. |
| **Digest** | Chuck's primary output — structured text ready to pass to an LLM or write to a file. |

---

## CLI Quickstart

```bash
# 1. Initialize
chuck init

# 2. Define a context
chuck add src "src/**/*.py"
chuck add docs "docs/**/*.md" "README.md"

# 3. Take a snapshot (baseline)
chuck snap src

# 4. Get a full context digest
chuck digest src

# 5. Work on files...

# 6. See what changed
chuck diff src

# 7. Get a digest of only changes
chuck diff-digest src

# 8. Check status
chuck status
```

### All CLI Commands

| Command | Description |
|---------|-------------|
| `chuck init [path]` | Initialize `.chuck/` in a directory |
| `chuck add <name> <paths...>` | Define a context with glob patterns |
| `chuck snap <name>` | Take a snapshot |
| `chuck diff <name>` | Show changes since last snapshot |
| `chuck digest <name>` | Output full context digest to stdout |
| `chuck diff-digest <name>` | Output digest of changes only |
| `chuck status [name]` | Show context metadata |
| `chuck ls` | List all contexts |
| `chuck reset [name]` | Clear snapshot history |
| `chuck docs <name>` | Generate `CHUCK.md` and `AGENTS.md` |

### Options

```bash
chuck digest src --budget 4000        # Chunk output to fit token budget
chuck digest src --format xml         # XML output instead of markdown
chuck digest src --format json        # JSON output
chuck digest src --output context.md  # Write to file

chuck diff src --json                 # Machine-readable diff
```

---

## Python API

```python
import chuck

# Initialize
c = chuck.init(".")

# Define contexts
c.context("src", ["src/**/*.py"])
c.context("docs", ["docs/**/*.md"])

# Snapshot
snap = c.snapshot("src")
print(f"Snapshotted {snap.file_count} files, {snap.total_tokens} tokens")

# Full digest
digest = c.digest("src")                          # str
digest = c.digest("src", token_budget=4000)       # list[str] if chunked
digest = c.digest("src", format="xml")            # XML format
digest = c.digest("src", format="json")           # JSON format

# Check what changed
diff = c.diff("src")
print(f"Changed: +{len(diff.added)} -{len(diff.removed)} ~{len(diff.modified)}")
print(f"Token delta: {diff.tokens_changed:+d}")
print(f"Has changes: {diff.has_changes}")

# Digest of only what changed
diff_digest = c.diff_digest("src")

# Status
status = c.status("src")
status = c.status()  # all contexts

# List contexts
contexts = c.contexts()

# Reset snapshots
c.reset("src")   # single context
c.reset()        # all contexts

# Generate docs
paths = c.docs("src")  # writes CHUCK.md and AGENTS.md
```

### Custom Token Counter

```python
import chuck

# Bring your own counter
def my_counter(text: str) -> int:
    return len(text.split())

c = chuck.init(".")
c.context("src", ["src/**/*.py"])
snap = c.snapshot("src", token_counter=my_counter)
digest = c.digest("src", token_counter=my_counter)
```

---

## Output Formats

### Markdown (default)

```markdown
# Context: src
## Snapshot: 2026-03-02T10:00:00Z | Files: 12 | Tokens: 3,847

### src/main.py (142 tokens)
​```python
[file content]
​```

### src/utils.py (89 tokens)
​```python
[file content]
​```
```

### XML

```xml
<chuck context="src" snapshot="2026-03-02T10:00:00Z" total_files="12" total_tokens="3847">
  <file path="src/main.py" tokens="142">
    <content><![CDATA[file content]]></content>
  </file>
</chuck>
```

### JSON

```json
{
  "context": "src",
  "snapshot": "2026-03-02T10:00:00Z",
  "files": [
    {"path": "src/main.py", "tokens": 142, "content": "..."}
  ],
  "meta": {"total_files": 12, "total_tokens": 3847}
}
```

---

## Token Budget and Chunking

When content exceeds the token budget, Chuck splits into independent chunks:

```bash
chuck digest src --budget 4000
# Returns multiple chunks if needed
```

```python
result = c.digest("src", token_budget=4000)
if isinstance(result, list):
    # Multiple chunks
    for i, chunk in enumerate(result):
        print(f"Chunk {i+1}/{len(result)}")
        send_to_llm(chunk)
else:
    # Fits in one chunk
    send_to_llm(result)
```

**Chunking rules:**
1. Never splits a file mid-content unless that single file exceeds the budget
2. Groups files in the same directory together when possible
3. Changed files appear in earlier chunks (for `diff-digest`)
4. Large files split at function/class boundaries (code), headings (markdown), or lines

---

## `.chuck/` Folder Structure

Chuck stores **metadata only** — never copies of your files.

```
.chuck/
├── config.json              # Context definitions and settings
└── contexts/
    └── <name>/
        ├── manifest.json    # Latest snapshot (for quick access)
        └── snapshots/
            ├── 2026-03-02T10-00-00Z.json
            └── ...
```

The `.chuck/` folder for a 500-file project stays under 1MB.

---

## `.chuckignore`

Place a `.chuckignore` at your project root using gitignore syntax:

```gitignore
# Chuck's ignore file
dist/
*.log
secrets.env
node_modules/
```

Default patterns (always applied):
```
.git/
.chuck/
node_modules/
__pycache__/
*.pyc
.env
```

Per-context ignore patterns:
```python
c.context("src", ["src/**/*.py"], ignore=["**/test_*.py", "**/_*.py"])
```

---

## Usage Patterns

### Track changes between sessions

```bash
chuck snap src          # Baseline before working
# ... make changes ...
chuck diff src          # What changed?
chuck diff-digest src | claude "review only the changes I made"
```

### Multiple contexts

```bash
chuck add backend "src/api/**/*.py" "src/models/**/*.py"
chuck add frontend "src/components/**/*.jsx"
chuck add docs "docs/**/*.md"

chuck snap backend
chuck snap frontend

chuck digest backend --budget 8000
chuck diff-digest frontend
```

### Generate docs for humans and agents

```bash
chuck docs src
# Writes:
#   CHUCK.md    — human-readable summary (file tree, token counts, changes)
#   AGENTS.md   — LLM-optimized context file (structured, front-loaded)
```

### CI/CD integration

```yaml
# .github/workflows/review.yml
- name: Snapshot baseline
  run: chuck snap src

- name: Run tests and build
  run: make test build

- name: Generate diff context for AI review
  run: chuck diff-digest src --format json > /tmp/context.json

- name: AI review (changed files only)
  run: cat /tmp/context.json | your-ai-review-tool
```

---

## Development

```bash
git clone https://github.com/chuck-context/chuck
cd chuck
pip install -e ".[dev]"
pytest
```

### Project structure

```
chuck/
├── pyproject.toml
├── src/
│   └── chuck/
│       ├── __init__.py   # Public API
│       ├── core.py       # Chuck class — main orchestrator
│       ├── context.py    # Context definition and file resolution
│       ├── snapshot.py   # Snapshot creation and diffing
│       ├── digest.py     # Digest generation and formatting
│       ├── chunker.py    # Token-aware content chunking
│       ├── tokens.py     # Token counting (tiktoken + fallback)
│       ├── ignore.py     # .chuckignore parser
│       ├── hasher.py     # File hashing (SHA-256)
│       └── cli.py        # CLI entry point
├── tests/                # 72 tests covering all modules
└── examples/
    ├── basic_usage.py
    ├── multi_context.py
    ├── claude_code.py
    └── ci_pipeline.py
```

---

## License

MIT — see [LICENSE](LICENSE).
