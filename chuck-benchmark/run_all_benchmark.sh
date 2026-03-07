#!/bin/bash
# run_all_benchmark.sh — Master orchestrator: run all 3 agent benchmarks
#
# Runs Goose, Aider, Claude CLI, and Claude API benchmarks sequentially,
# then generates a unified analysis with per-agent Chuck impact and taglines.
#
# Usage:
#   bash run_all_benchmark.sh [options]
#
# Options:
#   --skip-goose        Skip Goose benchmark
#   --skip-aider        Skip Aider benchmark
#   --skip-claude-cli   Skip Claude CLI benchmark
#   --skip-claude-api   Skip Claude API benchmark
#   --skip-detect       Skip Phase 0 detection for all agents
#   --analyze-only      Skip all benchmarks, just re-run analyze_benchmark.py
#
# Environment:
#   AIDER_MODEL        Model for Aider (default: claude-sonnet-4-6)
#   CLAUDE_MODEL       Model for Claude CLI (default: claude-sonnet-4-6)
#   CLAUDE_API_MODEL   Model for Claude API (default: claude-sonnet-4-6)
#   GOOSE_MODEL        Model label for Goose (default: goose)
#   ANTHROPIC_API_KEY  Required for Claude API runner

set -e

BENCH="$(cd "$(dirname "$0")" && pwd)"
cd "$BENCH"

SKIP_GOOSE=0
SKIP_AIDER=0
SKIP_CLAUDE_CLI=0
SKIP_CLAUDE_API=0
SKIP_DETECT=0
ANALYZE_ONLY=0

while [[ $# -gt 0 ]]; do
  case $1 in
    --skip-goose)      SKIP_GOOSE=1; shift ;;
    --skip-aider)      SKIP_AIDER=1; shift ;;
    --skip-claude-cli) SKIP_CLAUDE_CLI=1; shift ;;
    --skip-claude-api) SKIP_CLAUDE_API=1; shift ;;
    --skip-detect)     SKIP_DETECT=1; shift ;;
    --analyze-only)    ANALYZE_ONLY=1; shift ;;
    *) echo "Unknown argument: $1" >&2; exit 1 ;;
  esac
done

timestamp() { date '+%Y-%m-%d %H:%M:%S'; }
log()       { echo "[$(timestamp)] $*"; }

log "╔══════════════════════════════════════════════════════════════╗"
log "║           CHUCK INTEGRATED BENCHMARK — ALL AGENTS           ║"
log "╚══════════════════════════════════════════════════════════════╝"

if [[ "$ANALYZE_ONLY" -eq 0 ]]; then

  # ── Goose ────────────────────────────────────────────────────────────────
  if [[ "$SKIP_GOOSE" -eq 0 ]]; then
    log "▶ Starting Goose benchmark..."
    DETECT_FLAG=""
    [[ "$SKIP_DETECT" -eq 1 ]] && DETECT_FLAG="--skip-detect"
    bash "$BENCH/run_benchmark.sh" $DETECT_FLAG
    log "✓ Goose benchmark complete"
  else
    log "– Goose benchmark skipped"
  fi

  # ── Aider ────────────────────────────────────────────────────────────────
  if [[ "$SKIP_AIDER" -eq 0 ]]; then
    log "▶ Starting Aider benchmark..."
    DETECT_FLAG=""
    [[ "$SKIP_DETECT" -eq 1 ]] && DETECT_FLAG="--skip-detect"
    bash "$BENCH/run_aider_benchmark.sh" $DETECT_FLAG
    log "✓ Aider benchmark complete"
  else
    log "– Aider benchmark skipped"
  fi

  # ── Claude CLI ───────────────────────────────────────────────────────────
  if [[ "$SKIP_CLAUDE_CLI" -eq 0 ]]; then
    log "▶ Starting Claude CLI benchmark..."
    DETECT_FLAG=""
    [[ "$SKIP_DETECT" -eq 1 ]] && DETECT_FLAG="--skip-detect"
    bash "$BENCH/run_claude_cli_benchmark.sh" $DETECT_FLAG
    log "✓ Claude CLI benchmark complete"
  else
    log "– Claude CLI benchmark skipped"
  fi

  # ── Claude API ───────────────────────────────────────────────────────────
  if [[ "$SKIP_CLAUDE_API" -eq 0 ]]; then
    if [[ -z "${ANTHROPIC_API_KEY:-}" ]]; then
      log "WARNING: ANTHROPIC_API_KEY not set — skipping Claude API benchmark"
    else
      log "▶ Starting Claude API benchmark..."
      DETECT_FLAG=""
      [[ "$SKIP_DETECT" -eq 1 ]] && DETECT_FLAG="--skip-detect"
      python "$BENCH/run_claude_api_benchmark.py" $DETECT_FLAG
      log "✓ Claude API benchmark complete"
    fi
  else
    log "– Claude API benchmark skipped"
  fi

fi  # ANALYZE_ONLY

# ── Unified analysis ─────────────────────────────────────────────────────────
log "▶ Running unified analysis..."
if command -v python3 &>/dev/null; then
  python3 "$BENCH/analyze_benchmark.py"
elif command -v python &>/dev/null; then
  python "$BENCH/analyze_benchmark.py"
else
  log "WARNING: python not found — skipping analysis"
fi

log "╔══════════════════════════════════════════════════════════════╗"
log "║                   ALL BENCHMARKS DONE                       ║"
log "╚══════════════════════════════════════════════════════════════╝"
