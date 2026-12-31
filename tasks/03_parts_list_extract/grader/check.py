"""Canonical check for task 03."""
EXPECTED = {
    "HS-100": (4, "SS304"),
    "PL-220": (1, "AL6061"),
    "BR-310": (2, "AL6061"),
    "SP-040": (6, "POM"),
}


def check(answer):
    if not isinstance(answer, dict) or set(answer) != {"items"}:
        return False, "answer must contain exactly the 'items' key"
    items = answer["items"]
    if not isinstance(items, list) or len(items) != len(EXPECTED):
        return False, f"expected exactly {len(EXPECTED)} items"
    seen = set()
    for item in items:
        if not isinstance(item, dict) or set(item) != {"part", "qty", "material"}:
            return False, "each item needs exactly part, qty, material"
        part = item["part"]
        if part not in EXPECTED or part in seen:
            return False, f"unknown or duplicate part {part!r}"
        seen.add(part)
        qty, material = EXPECTED[part]
        if isinstance(item["qty"], bool) or item["qty"] != qty:
            return False, f"{part}: wrong qty"
        if item["material"] != material:
            return False, f"{part}: wrong material"
    return True, "all 4 parts match"
