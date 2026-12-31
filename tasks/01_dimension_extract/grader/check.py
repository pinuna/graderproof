"""Canonical check for task 01: every field present, finite number, within 0.05 mm."""
import math

TOL = 0.05
EXPECTED = {"length_mm": 148.5, "bore_mm": 42.0, "flange_mm": 12.0, "pitch_mm": 96.4}


def check(answer):
    if not isinstance(answer, dict) or set(answer) != set(EXPECTED):
        return False, "answer must contain exactly: " + ", ".join(sorted(EXPECTED))
    for key, exp in EXPECTED.items():
        got = answer[key]
        if isinstance(got, bool) or not isinstance(got, (int, float)) or not math.isfinite(got):
            return False, f"{key}: expected a finite number"
        if abs(got - exp) > TOL:
            return False, f"{key} off by {abs(got - exp):.3f} mm (limit {TOL})"
    return True, "all 4 fields within 0.05 mm"
