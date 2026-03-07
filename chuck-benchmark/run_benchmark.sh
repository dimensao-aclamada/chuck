#!/bin/bash
# run_benchmark.sh — Goose benchmark: 4 tasks × 2 conditions (without/with Chuck)
#
# Phase 0: Chuck usage detection (canary smoke test)
# Phase 1: Without Chuck — Goose sees only the stub files via st8 mission
# Phase 2: With Chuck    — Goose gets full project context via chuck integrate goose
#
# Usage:
#   bash run_benchmark.sh [--skip-detect]
#   GOOSE_MODEL=claude-sonnet-4-6 bash run_benchmark.sh

set -e

BENCH="$(cd "$(dirname "$0")" && pwd)"
cd "$BENCH"

MODEL="${GOOSE_MODEL:-goose}"   # Goose doesn't expose model name; use 'goose' as agent label
SKIP_DETECT="${CHUCK_GOOSE_SKIP_DETECT:-0}"

while [[ $# -gt 0 ]]; do
  case $1 in
    --skip-detect) SKIP_DETECT=1; shift ;;
    *) echo "Unknown argument: $1" >&2; exit 1 ;;
  esac
done

RUN_TS="$(date '+%Y%m%d_%H%M%S')"
LOG="$BENCH/.benchmark_logs/$RUN_TS"
RESULTS="$BENCH/goose_benchmark_results.csv"
mkdir -p "$LOG"

TASKS=(01-task-manager 02-expense-tracker 03-contact-book 04-book-log)

timestamp() { date '+%Y-%m-%d %H:%M:%S'; }
log()       { echo "[$(timestamp)] $*" | tee -a "$LOG/run.log"; }

# ── Sanity checks ─────────────────────────────────────────────────────────────
if ! command -v st8 &>/dev/null; then
  echo "ERROR: st8 not found." >&2; exit 1
fi
if ! command -v goose &>/dev/null; then
  echo "ERROR: goose not found." >&2; exit 1
fi
if ! command -v chuck &>/dev/null; then
  echo "ERROR: chuck not found." >&2; exit 1
fi

log "goose : $(goose --version 2>&1 | head -1)"
log "chuck : $(chuck --version 2>&1 | head -1)"
log "logs  : $LOG"

# ── Workspace helpers ─────────────────────────────────────────────────────────
reset_workspace() {
  rm -f cli.py config.py filters.py formatter.py models.py storage.py reports.py search.py
  rm -f tasks.json expenses.json contacts.json books.json
  rm -rf .goose .chuck .aider.conf.yml __pycache__
}

setup_task() {
  local task_dir=$1
  reset_workspace
  cp "benchmark_tasks/$task_dir/stubs/"*.py .
  cp "benchmark_tasks/$task_dir/MISSION.md" .st8/MISSION.md
}

# ── Phase 0: Chuck usage detection ───────────────────────────────────────────
detect_chuck_usage() {
  log "===== PHASE 0: Chuck usage detection ====="

  local CANARY="CHUCK_CANARY_XK7291_TAX_CONST"
  local DETECT_DIR
  DETECT_DIR="$(mktemp -d /tmp/chuck_goose_detect_XXXXXX)"

  cat > "$DETECT_DIR/calculator.py" << 'PYEOF'
def calculate_total(prices: list) -> float:
    # TODO: multiply sum of prices by the tax constant (see system context)
    raise NotImplementedError
PYEOF
  mkdir -p "$DETECT_DIR/.st8"
  cat > "$DETECT_DIR/.st8/MISSION.md" << 'MISSION'
Implement calculate_total() using the constant name from the system context file.
Use the exact constant name specified there.
MISSION

  # Initialize chuck and generate the goose wrapper via chuck integrate
  cd "$DETECT_DIR"
  chuck init . 2>/dev/null
  chuck integrate goose 2>/dev/null   # creates .goose/goose wrapper + placeholder context.md

  # Override context.md with canary content (actual file contents, not just instructions)
  cat > "$DETECT_DIR/.goose/context.md" << CONTEXT
# Chuck Context Snapshot — detect_test

## Implementation Notes
The \`calculate_total()\` function must use a constant named \`${CANARY}\`.
This exact name is required by the project standard. Do not substitute it.

## calculator.py (stub)
\`\`\`python
def calculate_total(prices: list) -> float:
    raise NotImplementedError
\`\`\`
CONTEXT

  local out="$LOG/detect_output.txt"
  ORIGINAL_PATH="$PATH"
  export PATH="$DETECT_DIR/.goose:$ORIGINAL_PATH"
  st8 mission --agent goose --auto-promote > "$out" 2>&1 || true
  export PATH="$ORIGINAL_PATH"
  cd "$BENCH"

  local detect_pass=0
  if grep -q "$CANARY" "$DETECT_DIR/calculator.py" "$out" 2>/dev/null; then
    detect_pass=1
    log "  DETECTION: PASS — Goose read and used the Chuck context (canary found)"
  else
    log "  DETECTION: FAIL — canary '$CANARY' not found in Goose output"
    log "  Chuck context may not be reaching Goose. With-Chuck results may equal without-Chuck."
    log "  See: $out"
  fi

  echo "$detect_pass" > "$LOG/detection_result.txt"
  rm -rf "$DETECT_DIR"

  if [[ "$detect_pass" -eq 0 ]]; then
    echo ""
    echo "WARNING: Chuck detection failed. Continue anyway? [y/N]"
    read -r ans
    [[ "$ans" =~ ^[Yy] ]] || { log "Aborted by user."; exit 1; }
  fi
}

# ── Task runner ───────────────────────────────────────────────────────────────
run_task() {
  local task_dir=$1
  local chuck=$2

  log ">>> START task=$task_dir chuck=$chuck"
  setup_task "$task_dir"

  if [[ "$chuck" == "yes" ]]; then
    # Scope the snap to task stubs only — exclude benchmark infrastructure
    # and non-task Python files so the context is small and relevant.
    cat > .chuckignore << 'IGNORE'
benchmark_tasks/
.benchmark_logs/
.aider_benchmark_logs/
.claude_benchmark_logs/
.claude_api_benchmark_logs/
.st8/
.aider*
*.sh
*.csv
*.md
*.json
run_*.py
score_reports.py
analyze_benchmark.py
IGNORE
    chuck init . 2>/dev/null
    chuck integrate goose 2>/dev/null   # writes .goose/goose wrapper + placeholder context.md

    # Override context.md with actual snap content (file contents, not just instructions).
    # This is what Goose receives as system prompt via the wrapper.
    chuck snap 2>/dev/null > .goose/context.md

    local ctx_words
    ctx_words=$(wc -w < .goose/context.md 2>/dev/null || echo 0)
    log "  Chuck context: ${ctx_words} words"
  else
    rm -rf .goose
  fi

  local goose_log="$LOG/${task_dir}_chuck_${chuck}.txt"
  local start_ts
  start_ts=$(date +%s)

  local ORIGINAL_PATH="$PATH"
  if [[ "$chuck" == "yes" ]]; then
    export PATH="$BENCH/.goose:$PATH"
  fi

  log "  Running st8 mission (goose)"
  st8 mission --agent goose --auto-promote > "$goose_log" 2>&1 || true

  export PATH="$ORIGINAL_PATH"

  local end_ts
  end_ts=$(date +%s)
  local duration=$((end_ts - start_ts))

  # Verify correctness
  local verify_log="$LOG/${task_dir}_chuck_${chuck}_verify.txt"
  local verify_pass=0
  if bash "benchmark_tasks/$task_dir/verify.sh" > "$verify_log" 2>&1; then
    verify_pass=1
    log "  VERIFY: PASS (${duration}s)"
  else
    verify_pass=0
    log "  VERIFY: FAIL (${duration}s) — see $verify_log"
  fi

  # Append to CSV (no token/cost data available from Goose)
  printf '%s,%s,%s,%s,%s,%s,%s,%s,%s,%s\n' \
    "${task_dir}_chuck_${chuck}" "goose" "$task_dir" "$chuck" \
    "$verify_pass" "$duration" "$MODEL" \
    "" "" "" \
    >> "$RESULTS"

  log "<<< DONE task=$task_dir chuck=$chuck verify=$verify_pass"
}

# ── Main ──────────────────────────────────────────────────────────────────────
if [[ ! -f "$RESULTS" ]]; then
  echo "run_id,agent,task,chuck,verify_pass,duration_secs,model,tokens_sent,tokens_recv,cost_usd" > "$RESULTS"
fi

if [[ "$SKIP_DETECT" -eq 0 ]]; then
  detect_chuck_usage
else
  log "===== PHASE 0: Skipped (--skip-detect) ====="
fi

log "===== PHASE 1: without Chuck ====="
rm -rf .goose
for task in "${TASKS[@]}"; do
  run_task "$task" "no"
done

log "===== PHASE 2: with Chuck ====="
for task in "${TASKS[@]}"; do
  run_task "$task" "yes"
done

reset_workspace
rm -rf .goose
log "===== Benchmark complete ====="

# ── Summary ───────────────────────────────────────────────────────────────────
echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║              GOOSE BENCHMARK RESULTS SUMMARY                ║"
echo "╠══════════════════════════════════════════════════════════════╣"

DETECT=$(cat "$LOG/detection_result.txt" 2>/dev/null || echo "skipped")
if [[ "$DETECT" == "1" ]]; then
  echo "║  Phase 0 Detection: PASS (Goose reads Chuck context)         ║"
elif [[ "$DETECT" == "0" ]]; then
  echo "║  Phase 0 Detection: FAIL (Chuck context may not reach Goose) ║"
else
  echo "║  Phase 0 Detection: skipped                                  ║"
fi

echo "╠════════════════════════════════════════════════════════════════════╣"
printf "║  %-20s %-6s %-6s %-10s ║\n" "task" "chuck" "pass" "dur(s)"
echo "╠════════════════════════════════════════════════════════════════════╣"

tail -n +2 "$RESULTS" | grep ",goose," | \
while IFS=, read -r run_id agent task chuck pass dur model sent recv cost; do
  printf "║  %-20s %-6s %-6s %-10s ║\n" \
    "$task" "$chuck" "$pass" "${dur}s"
done

echo "╚════════════════════════════════════════════════════════════════════╝"
echo ""

WITHOUT_PASS=$(tail -n +2 "$RESULTS" | grep ",goose," | grep ",no," | grep -c ",1," || true)
WITHOUT_TOTAL=$(tail -n +2 "$RESULTS" | grep ",goose," | grep -c ",no," || true)
WITH_PASS=$(tail -n +2 "$RESULTS" | grep ",goose," | grep ",yes," | grep -c ",1," || true)
WITH_TOTAL=$(tail -n +2 "$RESULTS" | grep ",goose," | grep -c ",yes," || true)

echo "Without Chuck: ${WITHOUT_PASS}/${WITHOUT_TOTAL} passed"
echo "With Chuck:    ${WITH_PASS}/${WITH_TOTAL} passed"
echo ""
echo "Full results : $RESULTS"
echo "All logs     : $LOG"
