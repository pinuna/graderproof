"""Canonical check for task 09."""
EXPECTED = {"critical_count": 1, "major_count": 2, "minor_count": 1, "checked": 12}


def check(answer):
    if not isinstance(answer, dict) or set(answer) != set(EXPECTED):
        return False, "answer must contain exactly: " + ", ".join(sorted(EXPECTED))
    for key, exp in EXPECTED.items():
        val = answer[key]
        if isinstance(val, bool) or not isinstance(val, int):
            return False, f"{key}: expected an integer, got {type(val).__name__}"
        if val != exp:
            return False, f"{key}={val} != {exp}"
    return True, "counts match"
