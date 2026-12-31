"""Canonical check for task 05."""
def check(result, expected):
    if not isinstance(result, dict):
        return False, f"expected dict, got {type(result).__name__}"
    if set(result) != set(expected):
        return False, f"keys mismatch: {sorted(result)}"
    if result.get("count") != expected["count"] or isinstance(result.get("count"), bool):
        return False, f"count {result.get('count')!r} != {expected['count']}"
    if result.get("thru") is not expected["thru"]:
        return False, f"thru {result.get('thru')!r} != {expected['thru']}"
    try:
        if abs(float(result.get("diameter_mm")) - expected["diameter_mm"]) > 1e-9:
            return False, f"diameter {result.get('diameter_mm')!r} != {expected['diameter_mm']}"
    except Exception:
        return False, "diameter_mm is not a number"
    return True, ""
