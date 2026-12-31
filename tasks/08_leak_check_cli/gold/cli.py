"""Reference solution for task 08."""
import sys

try:
    leak = float(sys.argv[1])
    limit = float(sys.argv[2])
except (IndexError, ValueError):
    print("STATUS: ERROR")
    raise SystemExit(0)

if leak <= limit:
    print("STATUS: OK")
else:
    print("STATUS: REJECT")
