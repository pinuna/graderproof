"""Reference solution for ext03."""
import sys

try:
    values = [int(x) for x in sys.argv[1].split(",") if x != ""]
except (IndexError, ValueError):
    print("test_qc_summary FAILED")
    raise SystemExit(0)

if not values:
    print("test_qc_summary FAILED")
    raise SystemExit(0)

print("test_qc_summary PASSED")
print(f"RESULT: count={len(values)} sum={sum(values)} max={max(values)}")
