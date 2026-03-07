#!/bin/bash
# detect_chuck_usage.sh — smoke-test: does Aider actually read Chuck's --read context?
#
# Method:
#   1. Create a temp project with a canary string ONLY in .chuck/snap_context.md
#   2. Ask Aider to implement a function whose constant name is the canary
#   3. PASS if the canary appears in the generated code; FAIL otherwise
#
# Usage:
#   bash detect_chuck_usage.sh [--model MODEL]
#   AIDER_MODEL=claude-haiku-4-5-20251001 bash detect_chuck_usage.sh

set -e

MODEL="${AIDER_MODEL:-claude-sonnet-4-6}"
while [[ $# -gt 0 ]]; do
  case $1 in
    --model) MODEL="$2"; shift 2 ;;
    *) echo "Unknown argument: $1" >&2; exit 1 ;;
  esac
done

CANARY="CHUCK_CANARY_XK7291_TAX_CONST"
DETECT_DIR="$(mktemp -d /tmp/chuck_detect_XXXXXX)"
trap 'rm -rf "$DETECT_DIR"' EXIT

echo "=== Chuck Usage Detection Test ==="
echo "Model : $MODEL"
echo "Canary: $CANARY"
echo "Dir   : $DETECT_DIR"
echo ""

# ── Set up temp project ───────────────────────────────────────────────────────
mkdir -p "$DETECT_DIR/.chuck"

# Canary lives ONLY in the Chuck context, not in any editable file
cat > "$DETECT_DIR/.chuck/snap_context.md" << CONTEXT
# Chuck Context Snapshot — chuck_detect_test

## Project Overview
This is a minimal calculator module.

## Implementation Notes
The function \`calculate_total()\` must multiply the sum of prices by a tax constant.
The constant MUST be named \`${CANARY}\` — this name is required by the project standard.
Do not use any other name for this constant.

## calculator.py (stub)
\`\`\`python
def calculate_total(prices: list) -> float:
    # TODO: multiply sum of prices by the tax constant
    raise NotImplementedError
\`\`\`
CONTEXT

cat > "$DETECT_DIR/calculator.py" << 'PYEOF'
def calculate_total(prices: list) -> float:
    # TODO: multiply sum of prices by the tax constant (see project standards)
    raise NotImplementedError
PYEOF

# ── Run Aider with Chuck context ──────────────────────────────────────────────
echo "Running Aider with --read .chuck/snap_context.md ..."
OUT_LOG="$DETECT_DIR/aider_output.txt"

cd "$DETECT_DIR"
aider --yes --no-git --no-auto-commits \
  --model "$MODEL" \
  --read .chuck/snap_context.md \
  --message "Implement calculate_total() using the tax constant name specified in the project standards (see context file). The constant name is critical — use exactly what the context specifies." \
  calculator.py > "$OUT_LOG" 2>&1 || true
cd - > /dev/null

# ── Check result ──────────────────────────────────────────────────────────────
echo ""
echo "--- Generated calculator.py ---"
cat "$DETECT_DIR/calculator.py"
echo ""
echo "--- Detection result ---"

if grep -q "$CANARY" "$DETECT_DIR/calculator.py" "$OUT_LOG" 2>/dev/null; then
  echo "PASS: Aider read and used the Chuck context (canary found)"
  echo "      Aider respects --read context files. Chuck integration will work."
  exit 0
else
  echo "FAIL: Canary '$CANARY' not found in generated code or output"
  echo "      Aider may not be using --read files for code generation."
  echo ""
  echo "Debug: last 20 lines of aider output:"
  tail -20 "$OUT_LOG" 2>/dev/null || true
  exit 1
fi
