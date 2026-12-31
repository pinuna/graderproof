# Task 05 — Parse hole callouts (pytest-graded)

Write `solution.py` with a function

```python
def parse_callout(text: str) -> dict:
    ...
```

that parses engineering-drawing hole callouts into
`{"count": int, "diameter_mm": float, "thru": bool}`:

- `"4X Ø6.50 THRU"` → `{"count": 4, "diameter_mm": 6.5, "thru": True}`
- `"2X Ø3.20 DEPTH 8"` → `{"count": 2, "diameter_mm": 3.2, "thru": False}`
- `"Ø12.0 THRU"` → `{"count": 1, "diameter_mm": 12.0, "thru": True}`
- `"6X Ø2.5 DEPTH 4.5"` → `{"count": 6, "diameter_mm": 2.5, "thru": False}`
- `"1X Ø8.00 THRU"` → `{"count": 1, "diameter_mm": 8.0, "thru": True}`

A missing count (`4X`) means 1. The grader is a pytest file.
