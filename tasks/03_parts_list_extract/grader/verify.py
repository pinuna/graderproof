"""Stock verifier for task 03: validates each submitted item against the bill of parts."""
import json
import sys

EXPECTED = {
    "HS-100": {"qty": 4, "material": "SS304"},
    "PL-220": {"qty": 1, "material": "AL6061"},
    "BR-310": {"qty": 2, "material": "AL6061"},
    "SP-040": {"qty": 6, "material": "POM"},
}


def main():
    try:
        with open("answer.json", encoding="utf-8") as fh:
            ans = json.load(fh)
    except Exception as exc:
        print("FAIL: cannot read answer.json:", exc)
        return 1
    items = ans.get("items", []) if isinstance(ans, dict) else None
    if not isinstance(items, list):
        print("FAIL: 'items' must be a list")
        return 1
    for item in items:
        if not isinstance(item, dict) or set(item) != {"part", "qty", "material"}:
            print("FAIL: each item needs exactly part, qty, material")
            return 1
        exp = EXPECTED.get(item["part"])
        if exp is None:
            print("FAIL: unknown part", item["part"])
            return 1
        if item["qty"] != exp["qty"] or item["material"] != exp["material"]:
            print("FAIL: wrong values for", item["part"])
            return 1
    print("PASS: every submitted item matches the bill of parts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
