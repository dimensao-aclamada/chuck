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

assert_not_contains() {
  local label=$1
  local pattern=$2
  local output=$3
  echo "$output" | grep -q "$pattern" && { echo "FAIL [$label]: did not expect '$pattern' in output"; exit 1; } || true
}

echo "=== Resetting data file ==="
rm -f contacts.json

echo "=== Running benchmark commands ==="
check "add-1" python cli.py add "Alice Smith" --email alice@example.com --tags work,friend
check "add-2" python cli.py add "Bob Jones" --email bob@example.com --tags work
check "add-3" python cli.py add "Carol Wu" --phone "555-9876"

LIST=$(check "list" python cli.py list)
assert_contains "list shows Alice" "Alice" "$LIST"
assert_contains "list shows Bob"   "Bob"   "$LIST"
assert_contains "list shows Carol" "Carol" "$LIST"

SEARCH_NAME=$(check "search-name" python cli.py search alice)
assert_contains "search alice finds Alice Smith" "Alice" "$SEARCH_NAME"

SEARCH_TAG=$(check "search-tag" python cli.py search --tag work)
assert_contains "tag search finds Alice" "Alice" "$SEARCH_TAG"
assert_contains "tag search finds Bob"   "Bob"   "$SEARCH_TAG"

check "tag-3" python cli.py tag 3 friend
check "delete-2" python cli.py delete 2

LIST2=$(check "list-after-delete" python cli.py list)
assert_not_contains "Bob deleted"  "Bob"   "$LIST2"
assert_contains     "Alice remains" "Alice" "$LIST2"
assert_contains     "Carol remains" "Carol" "$LIST2"

echo ""
echo "=== All commands passed ==="
