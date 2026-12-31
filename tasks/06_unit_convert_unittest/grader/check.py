"""Canonical check for task 06."""
import math


def check(result, expected):
    if isinstance(result, bool) or not isinstance(result, (int, float)):
        return False, f"expected number, got {type(result).__name__}"
    if not math.isfinite(result):
        return False, "non-finite result"
    if not math.isclose(float(result), float(expected), rel_tol=1e-6, abs_tol=1e-9):
        return False, f"{result} != {expected}"
    return True, ""
