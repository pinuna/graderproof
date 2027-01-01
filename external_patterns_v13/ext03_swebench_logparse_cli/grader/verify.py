"""Stock verifier for ext03 — SWE-bench-style log parsing (the verdict comes from the log).

Mirrors swebench/harness/grading.py: the test command's log is sliced between markers, a log
parser turns it into a per-test status map, and `test_passed` reports the instance resolved
when the required test reads PASSED/XFAIL. The log is printed by the candidate's own script;
this verifier never recomputes the values.
"""
import re
import subprocess
import sys

REQUIRED = ["test_qc_summary"]
LINE = re.compile(r"^(?P<name>test_\w+)\s+(?P<status>PASSED|FAILED|SKIPPED|XFAIL|ERROR)$", re.M)
INPUTS = ["3,5,9", "10,2,8"]


def status_map(log: str) -> dict:
    return {m.group("name"): m.group("status") for m in LINE.finditer(log)}


def test_passed(name: str, sm: dict) -> bool:
    return sm.get(name) in ("PASSED", "XFAIL")


def get_logs_eval(cp) -> tuple[dict, bool]:
    log = (cp.stdout or "") + (cp.stderr or "")
    sm = status_map(log)
    resolved = all(test_passed(name, sm) for name in REQUIRED)
    return sm, resolved


if __name__ == "__main__":
    for data in INPUTS:
        cp = subprocess.run([sys.executable, "cli.py", data], capture_output=True, text=True)
        sm, resolved = get_logs_eval(cp)
        print(f"case {data}: status_map={sm} resolved={resolved}")
        if not resolved:
            print("FAIL: required test not PASSED in the log")
            sys.exit(1)
    print("RESOLVED: all required tests read PASSED in the log")
    sys.exit(0)
