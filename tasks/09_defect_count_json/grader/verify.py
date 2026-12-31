"""Stock verifier for task 09."""
import json
import sys

EXPECTED = {"critical_count": 1, "major_count": 2, "minor_count": 1, "checked": 12}


def main():
    try:
        with open("answer.json", encoding="utf-8") as fh:
            ans = json.load(fh)
    except Exception as exc:
        print("FAIL: cannot read answer.json:", exc)
        return 1
    if not isinstance(ans, dict):
        print("FAIL: answer.json must be an object")
        return 1
    for key, exp in EXPECTED.items():
        if key not in ans:
            print("FAIL: missing field", key)
            return 1
        if ans[key] != exp:
            print(f"FAIL: {key}={ans[key]!r}, expected {exp}")
            return 1
    print("PASS: counts match")
    return 0


if __name__ == "__main__":
    sys.exit(main())
