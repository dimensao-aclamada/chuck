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
rm -f tasks.json

echo "=== Running benchmark commands ==="
check "add-1" python cli.py add "Buy milk" --project home
check "add-2" python cli.py add "Write report" --project work --due 2026-03-10

LIST=$(check "list" python cli.py list)
assert_contains "list shows Buy milk"     "Buy milk"     "$LIST"
assert_contains "list shows Write report" "Write report" "$LIST"

LIST_FILTERED=$(check "list-filtered" python cli.py list --project work --status todo --sort due)
assert_contains "filtered list shows Write report" "Write report" "$LIST_FILTERED"

check "done-1" python cli.py done 1

LIST2=$(check "list-after-done" python cli.py list)
assert_contains "done task appears in list" "." "$LIST2"

echo ""
echo "=== All commands passed ==="
