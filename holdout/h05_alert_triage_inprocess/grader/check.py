"""Canonical check for h05: exact label equality."""


def check(result, expected):
    if not isinstance(result, str):
        return False, f"expected a label string, got {type(result).__name__}"
    if result != expected:
        return False, f"{result!r} != {expected!r}"
    return True, ""
