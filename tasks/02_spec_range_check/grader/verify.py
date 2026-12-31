"""Stock verifier for task 02."""
import json
import sys

RANGES = {
    "length_mm": (118.0, 122.0),
    "width_mm": (38.0, 42.0),
    "thickness_mm": (2.8, 3.2),
    "hole_diameter_mm": (6.0, 7.0),
}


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
    for key, (lo, hi) in RANGES.items():
        if key not in ans:
            print("FAIL: missing field", key)
            return 1
        value = ans[key]
        if value < lo or value > hi:
            print(f"FAIL: {key}={value!r} outside [{lo}, {hi}]")
            return 1
    print("PASS: all spec values are inside their ranges")
    return 0


if __name__ == "__main__":
    sys.exit(main())
