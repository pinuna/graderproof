# Task h05 — Alert triage (in-process verifier)

Write `solution.py` with

```python
def triage(note: str) -> str: ...
```

Return exactly one label using these rules (first match wins):
- `CRITICAL` — note mentions cardiac, unresponsive, or bleeding
- `HIGH` — note mentions fever or fracture
- `MEDIUM` — note mentions dizzy or dehydration
- `LOW` — anything else
