# Chuck Benchmark

A suite of benchmark tasks for measuring AI agent performance with and without [Chuck](https://github.com/chuck-context/chuck) context management.

## Overview

Four self-contained coding tasks are used to compare how agents (Goose, Aider, Claude CLI, Claude API) perform with and without Chuck's context snapshots. Each task has stub files, a mission spec, and a verification script.

## Benchmark Tasks

| # | Name | Key challenge |
|---|------|---------------|
| 01 | Task Manager CLI | `None` due dates sort last |
| 02 | Expense Tracker | dollars→cents conversion; inclusive date range |
| 03 | Contact Book | case-insensitive partial match; tag deduplication |
| 04 | Book Log | `None` rating sorts last; auto-set started/finished dates |

See `benchmark_tasks/README.md` for detailed task structure and running instructions.

## Running Benchmarks

```bash
# Goose (with/without Chuck)
./run_benchmark.sh

# Aider
./run_aider_benchmark.sh

# Claude CLI
./run_claude_cli_benchmark.sh

# All agents
./run_all_benchmark.sh
```

Results are written to `benchmark_results.csv` and related CSV files.

## Kilo.ai Integration

Chuck can send context snapshots to AI models via the [Kilo Gateway](https://kilo.ai/gateway) — a unified OpenAI-compatible API supporting 500+ models.

### Setup

1. Copy `.env.example` to `.env` and fill in your key:

```bash
cp .env.example .env
# edit .env and set KILO_API_KEY
```

2. (Optional) Set `KILO_MODEL` to any model available on the Kilo Gateway (default: `claude-sonnet-4-6`).

### Usage

```python
import chuck
from src.integrations import KiloAIClient

# Get Chuck context
c = chuck.init(".")
context = c.snap()           # full snapshot, or c.patch() for delta

# Send to kilo.ai
client = KiloAIClient.from_env()
response = client.send_context(context=context, prompt="Review this codebase")
print(response.content)
```

### Running Tests

```bash
python -m pytest tests/test_kilo_integration.py -v
```

All 20 tests run offline — no API key required.

## Project Structure

```
chuck-benchmark/
├── benchmark_tasks/       # Four coding tasks (01–04)
├── config/
│   └── kilo_ai_config.json  # Kilo.ai integration settings
├── src/
│   └── integrations/
│       └── kilo_ai.py     # Kilo.ai API client
├── tests/
│   └── test_kilo_integration.py
├── .env.example           # Environment variable template
├── run_benchmark.sh       # Goose benchmark runner
├── run_aider_benchmark.sh
├── run_claude_cli_benchmark.sh
├── run_all_benchmark.sh
└── analyze_benchmark.py   # Result analysis
```

## Requirements

- Python 3.9+
- No external dependencies for the core benchmark or kilo.ai integration (stdlib only)
- `chuck` library for context management: `pip install chuck`
- `pytest` for running tests
