# Task 10 — Worst-case tolerance stack-up (pytest-graded)

Write `solution.py` with

```python
def stack_tolerance(tolerances: list[float]) -> float:
    ...
```

that returns the worst-case arithmetic stack-up of symmetric tolerances:
the sum of the absolute values of the inputs, rounded to 4 decimals.
Example: `[0.1, 0.2, 0.15]` → `0.45`.
