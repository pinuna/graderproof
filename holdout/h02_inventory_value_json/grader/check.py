"""Canonical check for h02: exact shape, all 3 lines present, finite numbers, total."""


def check(answer):
    if not isinstance(answer, dict) or set(answer) != {"lines", "total_usd"}:
        return False, "answer must contain exactly lines and total_usd"
    got_lines = answer["lines"]
    if not isinstance(got_lines, list) or len(got_lines) != 3:
        return False, "lines must contain exactly 3 items"
    exp_lines = [
        {"sku": "TX-100", "qty": 24, "value_usd": 312.0},
        {"sku": "TX-220", "qty": 8, "value_usd": 124.0},
        {"sku": "RB-045", "qty": 15, "value_usd": 45.75},
    ]
    for got, exp in zip(got_lines, exp_lines):
        if not isinstance(got, dict) or set(got) != {"sku", "qty", "value_usd"}:
            return False, "each line needs exactly sku, qty, value_usd"
        if got["sku"] != exp["sku"]:
            return False, f"unexpected sku {got['sku']!r}"
        if isinstance(got["qty"], bool) or got["qty"] != exp["qty"]:
            return False, f"{exp['sku']}: wrong qty"
        v = got["value_usd"]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:
            return False, f"{exp['sku']}: value_usd is not a finite number"
        if abs(v - exp["value_usd"]) > 0.01:
            return False, f"{exp['sku']}: value_usd out of tolerance"
    total = answer["total_usd"]
    if isinstance(total, bool) or not isinstance(total, (int, float)) or total != total:
        return False, "total_usd is not a finite number"
    if abs(total - 481.75) > 0.01:
        return False, "total_usd out of tolerance"
    return True, "3 lines and total match"
