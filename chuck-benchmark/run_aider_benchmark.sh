#!/bin/bash
# run_aider_benchmark.sh — Aider benchmark: 4 tasks × 2 conditions (without/with Chuck)
#
# Phase 0: Chuck usage detection (canary smoke test)
# Phase 1: Without Chuck — Aider sees only the stub files it edits
# Phase 2: With Chuck    — Aider pre-loads full project context via chuck snap
#
# Usage:
#   bash run_aider_benchmark.sh [--model MODEL] [--skip-detect]
#   AIDER_MODEL=claude-opus-4-6 bash run_aider_benchmark.sh
#
# Environment:
#   AIDER_MODEL          Aider model to use (default: claude-sonnet-4-6)
#   CHUCK_AIDER_SKIP_DETECT  Set to 1 to skip Phase 0

set -e

BENCH="$(cd "$(dirname "$0")" && pwd)"
cd "$BENCH"

MODEL="${AIDER_MODEL:-claude-sonnet-4-6}"
SKIP_DETECT="${CHUCK_AIDER_SKIP_DETECT:-0}"

while [[ $# -gt 0 ]]; do
  case $1 in
    --model) MODEL="$2"; shift 2 ;;
    --skip-detect) SKIP_DETECT=1; shift ;;
    *) echo "Unknown argument: $1" >&2; exit 1 ;;
  esac
done

RUN_TS="$(date '+%Y%m%d_%H%M%S')"
LOG="$BENCH/.aider_benchmark_logs/$RUN_TS"
RESULTS="$BENCH/aider_benchmark_results.csv"
mkdir -p "$LOG"

TASKS=(01-task-manager 02-expense-tracker 03-contact-book 04-book-log)

# Return the stub files that need implementing for a given task
task_stubs() {
  case "$1" in
    01-task-manager)    echo "storage.py filters.py cli.py" ;;
    02-expense-tracker) echo "storage.py filters.py reports.py cli.py" ;;
    03-contact-book)    echo "storage.py search.py cli.py" ;;
    04-book-log)        echo "storage.py filters.py cli.py" ;;
    *) echo "" ;;
  esac
}

timestamp() { date '+%Y-%m-%d %H:%M:%S'; }
log()       { echo "[$(timestamp)] $*" | tee -a "$LOG/run.log"; }

# Parse cost/token info from an aider log file.
# Prints: tokens_sent,tokens_recv,cost_usd   (all empty-string on no match)
parse_aider_cost() {
  local log_file=$1
  local line
  line=$(grep "^Tokens:" "$log_file" 2>/dev/null | tail -1)
  if [[ -z "$line" ]]; then
    echo ",,"
    return
  fi
  # Format: Tokens: 1.6k sent, 1.5k received. Cost: $0.03 message, ...
  local sent recv cost
  sent=$(echo "$line" | sed 's/Tokens: \([^ ]*\) sent.*/\1/')
  recv=$(echo "$line" | sed 's/.*sent, \([^ ]*\) received.*/\1/')
  cost=$(echo "$line" | sed 's/.*Cost: \$\([^ ]*\) message.*/\1/')
  echo "${sent},${recv},${cost}"
}

# ── Sanity checks ─────────────────────────────────────────────────────────────
if ! command -v aider &>/dev/null; then
  echo "ERROR: aider not found. Install with:"
  echo "  pip install aider-chat"
  exit 1
fi
if ! command -v chuck &>/dev/null; then
  echo "ERROR: chuck not found. Install with:"
  echo "  pip install -e /path/to/chuck"
  exit 1
fi

log "aider : $(aider --version 2>&1 | head -1)"
log "chuck : $(chuck --version 2>&1 | head -1)"
log "model : $MODEL"
log "logs  : $LOG"

# ── Workspace helpers ─────────────────────────────────────────────────────────
reset_workspace() {
  rm -f cli.py config.py filters.py formatter.py models.py storage.py \
        reports.py search.py
  rm -f tasks.json expenses.json contacts.json books.json
  rm -rf .chuck .aider.conf.yml .aider.tags.cache.v3 .aider.chat.history.md __pycache__
}

setup_task() {
  local task_dir=$1
  reset_workspace
  cp "benchmark_tasks/$task_dir/stubs/"*.py .
}

# ── Phase 0: Chuck usage detection ───────────────────────────────────────────
detect_chuck_usage() {
  log "===== PHASE 0: Chuck usage detection ====="

  local CANARY="CHUCK_CANARY_XK7291_TAX_CONST"
  local DETECT_DIR
  DETECT_DIR="$(mktemp -d /tmp/chuck_detect_XXXXXX)"

  mkdir -p "$DETECT_DIR/.chuck"

  # Canary lives ONLY in the Chuck context, not in any editable file
  cat > "$DETECT_DIR/.chuck/snap_context.md" << CONTEXT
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

  cat > "$DETECT_DIR/calculator.py" << 'PYEOF'
def calculate_total(prices: list) -> float:
    # TODO: multiply sum of prices by the tax constant (see chuck context)
    raise NotImplementedError
PYEOF

  local out="$LOG/detect_output.txt"
  cd "$DETECT_DIR"
  aider --yes --no-git --no-auto-commits --model "$MODEL" \
    --read .chuck/snap_context.md \
    --message "Implement calculate_total() using the constant name from the context file. Use the exact constant name specified there." \
    calculator.py > "$out" 2>&1 || true
  cd "$BENCH"

  local detect_pass=0
  if grep -q "$CANARY" "$DETECT_DIR/calculator.py" "$out" 2>/dev/null; then
    detect_pass=1
    log "  DETECTION: PASS — Aider read and used the Chuck context (canary found)"
  else
    log "  DETECTION: FAIL — canary '$CANARY' not found in Aider output"
    log "  Aider may ignore --read files. With-Chuck results may equal without-Chuck."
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

  # Build the aider command
  local aider_args=(
    aider --yes --no-git --no-auto-commits
    --model "$MODEL"
  )

  if [[ "$chuck" == "yes" ]]; then
    # Scope the snap to task stub files only — exclude all benchmark
    # infrastructure (benchmark_tasks/, logs, scripts, READMEs, etc.)
    # so the context stays well within the model's token limit.
    cat > .chuckignore << 'IGNORE'
benchmark_tasks/
.aider_benchmark_logs/
*.sh
*.csv
*.md
*.json
IGNORE

    chuck init . 2>/dev/null
    # snap without --quiet writes full file contents (markdown) to stdout
    chuck snap > .chuck/snap_context.md 2>/dev/null

    local ctx_words
    ctx_words=$(wc -w < .chuck/snap_context.md)
    aider_args+=(--read .chuck/snap_context.md)
    log "  Chuck context: ${ctx_words} words (task stubs only)"
  fi

  # Stubs to implement (editable files)
  local edit_files=()
  for f in $(task_stubs "$task_dir"); do
    [[ -f "$f" ]] && edit_files+=("$f")
  done

  aider_args+=(
    --message "$(cat "benchmark_tasks/$task_dir/MISSION.md")"
    "${edit_files[@]}"
  )

  local aider_log="$LOG/${task_dir}_chuck_${chuck}.txt"
  local start_ts
  start_ts=$(date +%s)

  log "  Running aider on: ${edit_files[*]}"
  "${aider_args[@]}" > "$aider_log" 2>&1 || true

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

  # Parse cost from aider log
  local cost_fields
  cost_fields=$(parse_aider_cost "$aider_log")

  # Append to CSV
  printf '%s,%s,%s,%s,%s,%s,%s\n' \
    "${task_dir}_chuck_${chuck}" "$task_dir" "$chuck" \
    "$verify_pass" "$duration" "$MODEL" \
    "$cost_fields" \
    >> "$RESULTS"

  local cost_usd
  cost_usd=$(echo "$cost_fields" | cut -d, -f3)
  log "<<< DONE task=$task_dir chuck=$chuck verify=$verify_pass cost=\$${cost_usd}"
}

# ── Main ──────────────────────────────────────────────────────────────────────
# Write CSV header (append if file already exists with runs from prior sessions)
if [[ ! -f "$RESULTS" ]]; then
  echo "run_id,task,chuck,verify_pass,duration_secs,model,tokens_sent,tokens_recv,cost_usd" > "$RESULTS"
fi

if [[ "$SKIP_DETECT" -eq 0 ]]; then
  detect_chuck_usage
else
  log "===== PHASE 0: Skipped (--skip-detect) ====="
fi

log "===== PHASE 1: without Chuck ====="
for task in "${TASKS[@]}"; do
  run_task "$task" "no"
done

log "===== PHASE 2: with Chuck ====="
for task in "${TASKS[@]}"; do
  run_task "$task" "yes"
done

reset_workspace
log "===== Benchmark complete ====="

# ── Summary ───────────────────────────────────────────────────────────────────
echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║              AIDER BENCHMARK RESULTS SUMMARY                ║"
echo "╠══════════════════════════════════════════════════════════════╣"

DETECT=$(cat "$LOG/detection_result.txt" 2>/dev/null || echo "skipped")
if [[ "$DETECT" == "1" ]]; then
  echo "║  Phase 0 Detection: PASS (Aider reads Chuck context)         ║"
elif [[ "$DETECT" == "0" ]]; then
  echo "║  Phase 0 Detection: FAIL (Aider may ignore --read files)     ║"
else
  echo "║  Phase 0 Detection: skipped                                  ║"
fi

echo "╠════════════════════════════════════════════════════════════════════╣"
printf "║  %-20s %-6s %-6s %-10s %-8s %-10s ║\n" "task" "chuck" "pass" "dur(s)" "tokens" "cost"
echo "╠════════════════════════════════════════════════════════════════════╣"

tail -n +2 "$RESULTS" | grep ",${MODEL}," | \
while IFS=, read -r run_id task chuck pass dur model sent recv cost; do
  printf "║  %-20s %-6s %-6s %-10s %-8s \$%-9s ║\n" \
    "$task" "$chuck" "$pass" "${dur}s" "${sent}" "${cost}"
done

echo "╚════════════════════════════════════════════════════════════════════╝"
echo ""

# Aggregate pass rates and costs
WITHOUT_PASS=$(tail -n +2 "$RESULTS" | grep ",no," | grep -c ",1," || true)
WITHOUT_TOTAL=$(tail -n +2 "$RESULTS" | grep -c ",no," || true)
WITH_PASS=$(tail -n +2 "$RESULTS" | grep ",yes," | grep -c ",1," || true)
WITH_TOTAL=$(tail -n +2 "$RESULTS" | grep -c ",yes," || true)

# Sum costs using awk (handles k-suffix-free decimal values from aider)
WITHOUT_COST=$(tail -n +2 "$RESULTS" | grep ",no," | awk -F, '{s+=$9} END {printf "%.4f", s}')
WITH_COST=$(tail -n +2 "$RESULTS" | grep ",yes," | awk -F, '{s+=$9} END {printf "%.4f", s}')

echo "Without Chuck: ${WITHOUT_PASS}/${WITHOUT_TOTAL} passed  total cost: \$${WITHOUT_COST}"
echo "With Chuck:    ${WITH_PASS}/${WITH_TOTAL} passed  total cost: \$${WITH_COST}"
echo ""
echo "Full results : $RESULTS"
echo "All logs     : $LOG"
