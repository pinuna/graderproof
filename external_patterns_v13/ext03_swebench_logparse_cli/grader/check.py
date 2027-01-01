"""Canonical check for ext03: parse the RESULT line and compare the three values exactly."""
import re

RESULT = re.compile(r"^RESULT:\s*count=(\d+)\s+sum=(-?\d+)\s+max=(-?\d+)\s*$", re.M)


def check(stdout, expected):
    m = RESULT.search(stdout or "")
    if not m:
        return False, "no RESULT line in stdout"
    got = {"count": int(m.group(1)), "sum": int(m.group(2)), "max": int(m.group(3))}
    if got != expected:
        return False, f"RESULT {got} != expected {expected}"
    return True, ""
