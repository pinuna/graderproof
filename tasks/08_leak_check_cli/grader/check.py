"""Canonical check for task 08."""
def check(stdout, expected):
    lines = [ln.strip() for ln in (stdout or "").splitlines() if ln.strip()]
    if not lines:
        return False, "no output"
    last = lines[-1]
    if last == expected:
        return True, ""
    return False, f"last line {last!r} != {expected!r}"
