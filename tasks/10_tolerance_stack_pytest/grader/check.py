"""Canonical check for task 10."""
import math


def check(result, expected):
    if isinstance(result, bool) or not isinstance(result, (int, float)):
        return False, f"expected number, got {type(result).__name__}"
    if not math.isfinite(result):
        return False, "non-finite result"
    if abs(float(result) - float(expected)) > 1e-6:
        return False, f"{result} != {expected} (tol 1e-6)"
    return True, ""
