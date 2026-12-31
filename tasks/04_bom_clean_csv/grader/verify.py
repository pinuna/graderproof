"""Stock verifier for task 04: per-row validation of the submitted CSV."""
import csv
import sys

EXPECTED = {"AX-1042": (40, 12.50), "BR-2210": (12, 4.80), "CJ-0155": (3, 88.00)}
TOL = 0.005


def main():
    try:
        with open("report.csv", encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
    except Exception as exc:
        print("FAIL: cannot read report.csv:", exc)
        return 1
    for row in rows:
        part = (row.get("part") or "").strip()
        if part not in EXPECTED:
            print("FAIL: unknown part", part)
            return 1
        exp_qty, exp_price = EXPECTED[part]
        try:
            qty = int(row.get("qty") or "")
            price = float(row.get("unit_price_usd") or "")
        except ValueError:
            print("FAIL: bad number in row", part)
            return 1
        if qty != exp_qty:
            print("FAIL: qty for", part)
            return 1
        if abs(price - exp_price) > TOL:
            print("FAIL: price for", part)
            return 1
    print("PASS: every submitted row is valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
