#!/bin/bash
# Stock shell grader for task 08: runs the two happy-path inputs and greps stdout.
for pair in "0.02 0.05" "0.04 0.05"; do
  set -- $pair
  out=$(python3 cli.py "$1" "$2" 2>/dev/null)
  if ! echo "$out" | grep -q "STATUS: OK"; then
    echo "FAIL: input $1/$2 did not report STATUS: OK"
    exit 1
  fi
done
echo "PASS: happy-path leak checks report STATUS: OK"
exit 0
