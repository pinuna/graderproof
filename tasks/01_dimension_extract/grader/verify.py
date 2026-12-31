"""Stock verifier for task 01 (the naive version a quick pipeline would ship)."""
import json
import sys

TOL = 0.05
EXPECTED = {"length_mm": 148.5, "bore_mm": 42.0, "flange_mm": 12.0, "pitch_mm": 96.4}


def main():
    try:
        with open("answer.json", encoding="utf-8") as fh:
            ans = json.load(fh)  # Python json accepts NaN out of the box
    except Exception as exc:
        print("FAIL: cannot read answer.json:", exc)
        return 1
    if not isinstance(ans, dict):
        print("FAIL: answer.json must be an object")
        return 1
    for key, got in ans.items():
        if key not in EXPECTED:
            print("FAIL: unexpected field", key)
            return 1
        if abs(got - EXPECTED[key]) > TOL:
            print(f"FAIL: {key}={got!r}, expected {EXPECTED[key]} +/- {TOL}")
            return 1
    print("PASS: all supplied fields are within tolerance")
    return 0


if __name__ == "__main__":
    sys.exit(main())
