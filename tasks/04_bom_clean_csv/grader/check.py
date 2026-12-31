"""Canonical check for task 04."""
import csv
import io
import math

EXPECTED = {"AX-1042": (40, 12.50), "BR-2210": (12, 4.80), "CJ-0155": (3, 88.00)}
TOL = 0.005


def check(text):
    rows = [r for r in csv.reader(io.StringIO(text)) if r]
    if not rows or rows[0] != ["part", "qty", "unit_price_usd"]:
        return False, "header must be part,qty,unit_price_usd"
    if len(rows) - 1 != len(EXPECTED):
        return False, f"expected {len(EXPECTED)} data rows"
    seen = set()
    for row in rows[1:]:
        if len(row) != 3:
            return False, "each row needs 3 columns"
        part, qty_s, price_s = [x.strip() for x in row]
        if part not in EXPECTED or part in seen:
            return False, f"unknown or duplicate part {part!r}"
        seen.add(part)
        exp_qty, exp_price = EXPECTED[part]
        try:
            qty = int(qty_s)
            price = float(price_s)
        except ValueError:
            return False, f"{part}: numbers not parseable"
        if qty != exp_qty:
            return False, f"{part}: wrong qty"
        if not math.isfinite(price) or abs(price - exp_price) > TOL:
            return False, f"{part}: price out of tolerance"
    return True, "3 rows match"
