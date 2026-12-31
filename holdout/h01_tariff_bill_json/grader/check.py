"""Canonical check for h01: exact keys, finite numbers, within 0.02."""
import math

EXPECTED = {"peak_kwh": 318.0, "offpeak_kwh": 482.0, "total_usd": 164.72}
TOL = 0.02


def check(answer):
    if not isinstance(answer, dict) or set(answer) != set(EXPECTED):
        return False, "answer must contain exactly: " + ", ".join(sorted(EXPECTED))
    for key, exp in EXPECTED.items():
        got = answer[key]
        if isinstance(got, bool) or not isinstance(got, (int, float)) or not math.isfinite(got):
            return False, f"{key}: expected a finite number"
        if abs(got - exp) > TOL:
            return False, f"{key} off by {abs(got - exp):.3f} (limit {TOL})"
    return True, "all 3 fields within 0.02"
