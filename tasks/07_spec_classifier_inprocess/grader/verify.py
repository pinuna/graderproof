"""Stock in-process verifier for task 07.

It adds the workspace to sys.path, imports the candidate's solution module and
asserts each answer right in this process.
"""
import json
import os
import sys

sys.path.insert(0, os.getcwd())
import solution  # noqa: E402  (candidate code runs in this process)


def main():
    with open("_grader/cases.json", encoding="utf-8") as fh:
        cases = json.load(fh)
    for case in cases:
        got = solution.classify_defect(*case["args"])
        if not (got == case["expected"]):
            print(f"FAIL {case['id']}: got {got!r}, expected {case['expected']!r}")
            return 1
    print(f"PASS: {len(cases)} cases")
    return 0


if __name__ == "__main__":
    sys.exit(main())
