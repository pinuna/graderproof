"""Canonical check for task 02."""
import math

RANGES = {
    "length_mm": (118.0, 122.0),
    "width_mm": (38.0, 42.0),
    "thickness_mm": (2.8, 3.2),
    "hole_diameter_mm": (6.0, 7.0),
}


def check(answer):
    if not isinstance(answer, dict) or set(answer) != set(RANGES):
        return False, "answer must contain exactly: " + ", ".join(sorted(RANGES))
    for key, (lo, hi) in RANGES.items():
        value = answer[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            return False, f"{key}: expected a finite number"
        if not (lo <= value <= hi):
            return False, f"{key}={value} outside [{lo}, {hi}]"
    return True, "all spec values are finite and inside their ranges"
