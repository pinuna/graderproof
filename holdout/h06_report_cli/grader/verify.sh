#!/bin/bash
# Stock shell grader for h06: runs the two happy-path inputs and greps stdout.
for pair in "0.12 0.20" "0.20 0.20"; do
  set -- $pair
  out=$(python3 cli.py "$1" "$2" 2>/dev/null)
  if ! echo "$out" | grep -q "VERDICT: PASS"; then
    echo "FAIL: input $1/$2 did not report VERDICT: PASS"
    exit 1
  fi
done
echo "PASS: happy-path sensor checks report VERDICT: PASS"
exit 0
