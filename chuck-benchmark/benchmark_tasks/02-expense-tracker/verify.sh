#!/bin/bash
set -e

check() {
  local label=$1; shift
  local output
  output=$("$@" 2>&1) || { echo "FAIL [$label]: command exited non-zero"; echo "$output"; exit 1; }
  echo "$output"
}

assert_contains() {
  local label=$1
  local pattern=$2
  local output=$3
  echo "$output" | grep -q "$pattern" || { echo "FAIL [$label]: expected '$pattern' in output"; echo "$output"; exit 1; }
}

echo "=== Resetting data file ==="
rm -f expenses.json

echo "=== Running benchmark commands ==="
check "add-1" python cli.py add 12.50 --category food --desc "lunch"
check "add-2" python cli.py add 45.00 --category transport --desc "taxi to airport"
check "add-3" python cli.py add 8.99 --category food --desc "coffee and snack"

LIST=$(check "list" python cli.py list)
assert_contains "list shows lunch" "lunch" "$LIST"
assert_contains "list shows taxi"  "taxi"  "$LIST"

LIST_FOOD=$(check "list-filtered" python cli.py list --category food --sort amount)
assert_contains "food list shows lunch"  "lunch"  "$LIST_FOOD"
assert_contains "food list shows coffee" "coffee" "$LIST_FOOD"

SUMMARY=$(check "summary" python cli.py summary)
assert_contains "summary shows food"      "food"      "$SUMMARY"
assert_contains "summary shows transport" "transport" "$SUMMARY"

echo ""
echo "=== All commands passed ==="
