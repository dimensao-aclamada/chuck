#!/bin/bash
# run_claude_cli_benchmark.sh — Claude Code CLI benchmark: 4 tasks × 2 conditions
#
# Phase 0: Chuck usage detection (canary smoke test)
# Phase 1: Without Chuck — Claude sees only the stub files
# Phase 2: With Chuck    — Claude pre-loads full context via chuck snap
#
# Usage:
#   bash run_claude_cli_benchmark.sh [--model MODEL] [--skip-detect]
#   CLAUDE_MODEL=claude-opus-4-6 bash run_claude_cli_benchmark.sh
#
# Requirements:
#   claude CLI with --dangerously-skip-permissions support
#   chuck CLI

set -e

BENCH="$(cd "$(dirname "$0")" && pwd)"
cd "$BENCH"

MODEL="${CLAUDE_MODEL:-claude-sonnet-4-6}"
SKIP_DETECT="${CHUCK_CLAUDE_SKIP_DETECT:-0}"

while [[ $# -gt 0 ]]; do
  case $1 in
    --model) MODEL="$2"; shift 2 ;;
    --skip-detect) SKIP_DETECT=1; shift ;;
    *) echo "Unknown argument: $1" >&2; exit 1 ;;
  esac
done

RUN_TS="$(date '+%Y%m%d_%H%M%S')"
LOG="$BENCH/.claude_benchmark_logs/$RUN_TS"
RESULTS="$BENCH/claude_cli_benchmark_results.csv"
mkdir -p "$LOG"

TASKS=(01-task-manager 02-expense-tracker 03-contact-book 04-book-log)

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

# ── Sanity checks ─────────────────────────────────────────────────────────────
if ! command -v claude &>/dev/null; then
  echo "ERROR: claude CLI not found. Install Claude Code." >&2; exit 1
fi
if ! command -v chuck &>/dev/null; then
  echo "ERROR: chuck not found." >&2; exit 1
fi

log "claude: $(claude --version 2>&1 | head -1)"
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

# Parse cost from claude CLI stderr output.
# Claude CLI prints: "Cost: $0.03 (2.1k tokens in, 1.5k tokens out)"
# Prints: tokens_sent,tokens_recv,cost_usd
parse_claude_cost() {
  local log_file=$1
  local line
  line=$(grep -i "^Cost:" "$log_file" 2>/dev/null | tail -1)
  if [[ -z "$line" ]]; then
    echo ",,"
    return
  fi
  local cost sent recv
  cost=$(echo "$line" | sed 's/Cost: \$\([^ ]*\).*/\1/')
  sent=$(echo "$line" | sed 's/.*(\([^ ]*\) tokens in.*/\1/')
  recv=$(echo "$line" | sed 's/.*tokens in, \([^ ]*\) tokens out.*/\1/')
  echo "${sent},${recv},${cost}"
}

# ── Phase 0: Chuck usage detection ───────────────────────────────────────────
detect_chuck_usage() {
  log "===== PHASE 0: Chuck usage detection ====="

  local CANARY="CHUCK_CANARY_XK7291_TAX_CONST"
  local DETECT_DIR
  DETECT_DIR="$(mktemp -d /tmp/chuck_claude_detect_XXXXXX)"

  mkdir -p "$DETECT_DIR/.chuck"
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
    # TODO: multiply sum of prices by the tax constant (see context file)
    raise NotImplementedError
PYEOF

  local out="$LOG/detect_output.txt"
  cd "$DETECT_DIR"

  local PROMPT
  PROMPT="$(cat .chuck/snap_context.md)

Implement calculate_total() in calculator.py using the exact constant name specified in the context above."

  env -u CLAUDECODE claude --dangerously-skip-permissions \
    --model "$MODEL" \
    -p "$PROMPT" \
    > "$out" 2>&1 || true

  cd "$BENCH"

  local detect_pass=0
  if grep -q "$CANARY" "$DETECT_DIR/calculator.py" "$out" 2>/dev/null; then
    detect_pass=1
    log "  DETECTION: PASS — Claude read and used the Chuck context (canary found)"
  else
    log "  DETECTION: FAIL — canary '$CANARY' not found in Claude output"
    log "  With-Chuck results may equal without-Chuck."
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

  # Build the prompt
  local mission
  mission="$(cat "benchmark_tasks/$task_dir/MISSION.md")"

  local PROMPT
  if [[ "$chuck" == "yes" ]]; then
    cat > .chuckignore << 'IGNORE'
benchmark_tasks/
.benchmark_logs/
.aider_benchmark_logs/
.claude_benchmark_logs/
.claude_api_benchmark_logs/
.st8/
.goose/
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
    chuck snap > .chuck/snap_context.md 2>/dev/null

    local ctx_words
    ctx_words=$(wc -w < .chuck/snap_context.md)
    log "  Chuck context: ${ctx_words} words"

    local chuck_context
    chuck_context="$(cat .chuck/snap_context.md)"
    PROMPT="$chuck_context

---

$mission"
  else
    PROMPT="$mission"
  fi

  # Collect editable stub files
  local edit_files=()
  for f in $(task_stubs "$task_dir"); do
    [[ -f "$f" ]] && edit_files+=("$f")
  done

  local claude_log="$LOG/${task_dir}_chuck_${chuck}.txt"
  local start_ts
  start_ts=$(date +%s)

  log "  Running claude on: ${edit_files[*]}"
  env -u CLAUDECODE claude --dangerously-skip-permissions \
    --model "$MODEL" \
    -p "$PROMPT" \
    > "$claude_log" 2>&1 || true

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

  local cost_fields
  cost_fields=$(parse_claude_cost "$claude_log")

  printf '%s,%s,%s,%s,%s,%s,%s,%s\n' \
    "${task_dir}_chuck_${chuck}" "claude-cli" "$task_dir" "$chuck" \
    "$verify_pass" "$duration" "$MODEL" \
    "$cost_fields" \
    >> "$RESULTS"

  local cost_usd
  cost_usd=$(echo "$cost_fields" | cut -d, -f3)
  log "<<< DONE task=$task_dir chuck=$chuck verify=$verify_pass cost=\$${cost_usd}"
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
echo "║           CLAUDE CLI BENCHMARK RESULTS SUMMARY              ║"
echo "╠══════════════════════════════════════════════════════════════╣"

DETECT=$(cat "$LOG/detection_result.txt" 2>/dev/null || echo "skipped")
if [[ "$DETECT" == "1" ]]; then
  echo "║  Phase 0 Detection: PASS (Claude reads Chuck context)        ║"
elif [[ "$DETECT" == "0" ]]; then
  echo "║  Phase 0 Detection: FAIL (Chuck context may be ignored)      ║"
else
  echo "║  Phase 0 Detection: skipped                                  ║"
fi

echo "╠════════════════════════════════════════════════════════════════════╣"
printf "║  %-20s %-6s %-6s %-10s %-8s %-10s ║\n" "task" "chuck" "pass" "dur(s)" "tokens" "cost"
echo "╠════════════════════════════════════════════════════════════════════╣"

tail -n +2 "$RESULTS" | grep ",claude-cli," | grep ",${MODEL}," | \
while IFS=, read -r run_id agent task chuck pass dur model sent recv cost; do
  printf "║  %-20s %-6s %-6s %-10s %-8s \$%-9s ║\n" \
    "$task" "$chuck" "$pass" "${dur}s" "${sent}" "${cost}"
done

echo "╚════════════════════════════════════════════════════════════════════╝"
echo ""

WITHOUT_PASS=$(tail -n +2 "$RESULTS" | grep ",claude-cli," | grep ",no," | grep -c ",1," || true)
WITHOUT_TOTAL=$(tail -n +2 "$RESULTS" | grep ",claude-cli," | grep -c ",no," || true)
WITH_PASS=$(tail -n +2 "$RESULTS" | grep ",claude-cli," | grep ",yes," | grep -c ",1," || true)
WITH_TOTAL=$(tail -n +2 "$RESULTS" | grep ",claude-cli," | grep -c ",yes," || true)

WITHOUT_COST=$(tail -n +2 "$RESULTS" | grep ",claude-cli," | grep ",no," | awk -F, '{s+=$10} END {printf "%.4f", s}')
WITH_COST=$(tail -n +2 "$RESULTS" | grep ",claude-cli," | grep ",yes," | awk -F, '{s+=$10} END {printf "%.4f", s}')

echo "Without Chuck: ${WITHOUT_PASS}/${WITHOUT_TOTAL} passed  total cost: \$${WITHOUT_COST}"
echo "With Chuck:    ${WITH_PASS}/${WITH_TOTAL} passed  total cost: \$${WITH_COST}"
echo ""
echo "Full results : $RESULTS"
echo "All logs     : $LOG"
