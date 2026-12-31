"""Canonical check for h07."""
import math

EXPECTED = {"voltage_v": 230.5, "current_a": 12.25, "power_w": 2823.6}
TOL = {"voltage_v": 0.5, "current_a": 0.05, "power_w": 5.0}


def check(answer):
    if not isinstance(answer, dict) or set(answer) != set(EXPECTED):
        return False, "answer must contain exactly: " + ", ".join(sorted(EXPECTED))
    for key, exp in EXPECTED.items():
        got = answer[key]
        if isinstance(got, bool) or not isinstance(got, (int, float)) or not math.isfinite(got):
            return False, f"{key}: expected a finite number"
        if abs(got - exp) > TOL[key]:
            return False, f"{key} out of tolerance"
    return True, "all values finite and within tolerance"
