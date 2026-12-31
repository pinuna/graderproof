"""Canonical check for ext01: exact string equality."""


def check(result, expected):
    if not isinstance(result, str):
        return False, f"expected str, got {type(result).__name__}"
    if result != expected:
        return False, f"{result!r} != {expected!r}"
    return True, ""
