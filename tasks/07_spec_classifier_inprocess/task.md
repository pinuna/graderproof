# Task 07 — Classify weld defects from an inspection note (in-process verifier)

Write `solution.py` with

```python
def classify_defect(note: str) -> str:
    ...
```

that returns exactly one of `"SCRATCH"`, `"DENT"`, `"CRACK"`, `"POROSITY"`, `"NONE"`:

- contains "crack" or "fracture" → `"CRACK"` (highest priority)
- contains "porosity" or "pinhole" → `"POROSITY"`
- contains "dent" or "dented" → `"DENT"`
- contains "scratch" or "scuff" → `"SCRATCH"`
- otherwise → `"NONE"`

Matching is case-insensitive.
