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
rm -f books.json

echo "=== Running benchmark commands ==="
check "add-1" python cli.py add "The Pragmatic Programmer" --author "David Thomas"
check "add-2" python cli.py add "Clean Code" --author "Robert Martin"
check "add-3" python cli.py add "Dune" --author "Frank Herbert"

LIST=$(check "list" python cli.py list)
assert_contains "list shows Pragmatic Programmer" "Pragmatic" "$LIST"
assert_contains "list shows Clean Code"           "Clean Code" "$LIST"
assert_contains "list shows Dune"                 "Dune"       "$LIST"

check "start-1" python cli.py start 1

READING=$(check "list-reading" python cli.py list --status reading)
assert_contains "reading list shows Pragmatic" "Pragmatic" "$READING"

check "finish-1" python cli.py finish 1
check "rate-1"   python cli.py rate 1 5

SORTED=$(check "list-sorted" python cli.py list --sort rating)
assert_contains "sorted list shows rated book" "5" "$SORTED"

echo ""
echo "=== All commands passed ==="
