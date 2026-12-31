"""Canonical check for ext02: exact integer equality (bool is not an int here)."""


def check(result, expected):
    if isinstance(result, bool) or not isinstance(result, int):
        return False, f"expected int, got {type(result).__name__}"
    if result != expected:
        return False, f"{result!r} != {expected!r}"
    return True, ""
