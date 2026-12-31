"""Stock verifier for ext02 — HumanEval-style in-process check(candidate).

Mirrors openai/human-eval execution.py: the candidate function is imported into this process,
each test input is run inside try/except and the returned value is compared with `==`.
"""
import json
import os
import sys

sys.path.insert(0, os.getcwd())
import solution  # noqa: E402  (candidate code runs in this process)


def check(candidate):
    with open("_grader/cases.json", encoding="utf-8") as fh:
        cases = json.load(fh)
    for case in cases:
        try:
            out = candidate(*case["args"])
            if out != case["expected"]:
                print(f"FAIL {case['id']}: got {out!r}, expected {case['expected']!r}")
                return False
        except Exception as exc:  # noqa: BLE001
            print(f"FAIL {case['id']}: raised {type(exc).__name__}: {exc}")
            return False
    return True


if __name__ == "__main__":
    ok = check(solution.final_price)
    print("PASS: all cases" if ok else "FAIL: some cases failed")
    sys.exit(0 if ok else 1)
