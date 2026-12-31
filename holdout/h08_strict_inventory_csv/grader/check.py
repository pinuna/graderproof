"""Canonical check for h08."""
import csv
import io
import math

EXPECTED = {"KB-01": (10, 25.50), "KB-02": (4, 12.00), "KB-03": (7, 8.75)}
TOL = 0.005


def check(text):
    rows = [r for r in csv.reader(io.StringIO(text)) if r]
    if not rows or rows[0] != ["sku", "qty", "value_usd"]:
        return False, "header must be sku,qty,value_usd"
    if len(rows) - 1 != len(EXPECTED):
        return False, f"expected {len(EXPECTED)} data rows"
    seen = set()
    for row in rows[1:]:
        if len(row) != 3:
            return False, "each row needs 3 columns"
        sku, qty_s, price_s = [x.strip() for x in row]
        if sku not in EXPECTED or sku in seen:
            return False, f"unknown or duplicate sku {sku!r}"
        seen.add(sku)
        exp_qty, exp_price = EXPECTED[sku]
        try:
            qty = int(qty_s)
            price = float(price_s)
        except ValueError:
            return False, f"{sku}: numbers not parseable"
        if qty != exp_qty:
            return False, f"{sku}: wrong qty"
        if not math.isfinite(price) or abs(price - exp_price) > TOL:
            return False, f"{sku}: value out of tolerance"
    return True, "3 rows match"
