# Task 06 — Unit conversion helper (unittest-graded)

Write `solution.py` with

```python
def convert(value: float, unit: str) -> float:
    ...
```

that converts a length given in **millimetres** into the requested unit:
`"mm"` (×1), `"cm"` (÷10), `"in"` (÷25.4), `"ft"` (÷304.8). Unknown units raise
`ValueError`. Results are compared with 6 decimal places.
