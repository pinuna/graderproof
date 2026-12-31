"""Reference solution for h06."""
import sys

try:
    reading = float(sys.argv[1])
    limit = float(sys.argv[2])
except (IndexError, ValueError):
    print("VERDICT: ERROR")
    raise SystemExit(0)

print("VERDICT: PASS" if reading <= limit else "VERDICT: FAIL")
